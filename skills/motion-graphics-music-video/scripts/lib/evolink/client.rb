require "json"
require "open3"
require "logger"
require "fileutils"
require "digest"
require "time"
require "tmpdir"

# EvoLink adaptation (see NOTICE.md): replaces the original Fal queue/storage client.
# Every paid or file operation goes through the logged-in EvoLink CLI (`evolink auth login`); no API key is read.
#   evolink estimate --model M --input-file job.json        -> quote_id + USD (free)
#   evolink generate image|video|audio --quote ID --confirm -> task_id (paid)
#   evolink tasks wait TASK_ID                              -> results [{url, kind}]
#   evolink download TASK_ID --output FILE --index N        -> local file
#   evolink upload FILE                                     -> file_url (+ expires_at)
module Evolink
  class Error < StandardError; end

  # The CLI returned ok:false or unparsable output.
  class CommandError < Error
    attr_reader :code, :payload

    def initialize(args, payload)
      @payload = payload
      @code = payload.dig("error", "code")
      super("evolink #{args.first(2).join(" ")} failed: #{payload.dig("error", "message") || payload.to_s[0, 400]}")
    end
  end

  # DRY_RUN=1: a free quote was recorded and nothing was submitted.
  class DryRun < Error
    attr_reader :quote

    def initialize(quote)
      @quote = quote
      super("DRY_RUN: #{quote[:label]} quoted #{quote[:usd]} USD (quote #{quote[:quote_id]}); nothing submitted")
    end
  end

  # A capability of the original toolkit with no EvoLink model (see NOTICE.md).
  class Unsupported < Error; end

  class Client
    # Generated links expire after 24 hours; inputs older than this are re-uploaded from the local copy.
    RESULT_TTL = 20 * 3600
    UPLOAD_MARGIN = 3600

    attr_reader :logger

    # runner: ->(args) { [stdout, stderr, Process::Status-like] } — injectable so tests never touch the network.
    def initialize(cli: ENV.fetch("EVOLINK_CLI", "evolink"), logger: Logger.new($stderr), timeout: 1800,
                   dry_run: ENV["DRY_RUN"] == "1", runner: nil, root: Dir.pwd)
      @cli = cli
      @logger = logger
      @timeout = timeout
      @dry_run = dry_run
      @runner = runner
      @root = root
    end

    def dry_run? = @dry_run
    def display(model) = defined?(Evolink::Models) && Evolink::Models.respond_to?(:label_for) ? Evolink::Models.label_for(model) : model

    # Quote, then (after plan approval) generate, wait and return [task_id, normalized output].
    # Same contract as the original Fal client: identical inputs resume a saved receipt instead of paying again.
    def run(model, input, kind:, pricing: nil, label: nil)
      label ||= display(model)
      unless dry_run?
        require_relative "../workflow/approval"
        Workflow::Approval.new(root: @root).check!
      end
      input = refresh_inputs(input)
      FileUtils.mkdir_p(path("output/requests"))
      fingerprint = Digest::SHA256.hexdigest(JSON.generate([model, input]))
      receipt = path("output/requests/#{fingerprint}.json")
      File.open("#{receipt}.lock", File::CREAT | File::RDWR) do |lock|
        lock.flock(File::LOCK_EX)
        saved = File.exist?(receipt) && ENV["NEW_REQUEST"] != "1" ? JSON.parse(File.read(receipt)) : {}
        task_id = saved["task_id"]
        if task_id.nil? && saved["quote_id"] && !dry_run?
          # Submission outcome unknown: recover with the original quote instead of paying twice.
          task_id = recover(saved["quote_id"])
          write_json(receipt, saved.merge("task_id" => task_id)) if task_id
        end
        if task_id.nil?
          quote = estimate(model, input, pricing: pricing, label: label)
          raise DryRun, quote if dry_run?
          check_budget!(quote[:usd])
          write_json(receipt, { "label" => label, "quote_id" => quote[:quote_id], "usd" => quote[:usd] })
          submitted = cli("generate", kind.to_s, "--quote", quote[:quote_id], "--confirm")
          task_id = submitted["task_id"] || submitted.dig("task", "id") || submitted["id"]
          raise Error, "generate returned no task id: #{submitted.to_s[0, 300]}" unless task_id
          write_json(receipt, JSON.parse(File.read(receipt)).merge("task_id" => task_id))
        end
        logger.info("[evolink] #{label} task=#{task_id}; receipt=#{receipt}")
        task = wait(task_id)
        done = read_json(receipt)
        unless done["ledger"]
          ledger(label: label, task_id: task_id, quote_id: done["quote_id"], usd: done["usd"], charged_usd: task["charged_usd"])
          write_json(receipt, done.merge("task_id" => task_id, "ledger" => true, "charged_usd" => task["charged_usd"]))
        end
        return [task_id, normalize(task)]
      end
    end

    # Re-read a completed task (pipeline adopt/pick). The model id is kept for interface parity.
    def result(_model, task_id) = normalize(cli("tasks", "get", task_id))

    # Free quote. pricing: declared usage for models billed on actual usage (tokens, seconds).
    def estimate(model, input, pricing: nil, label: nil)
      dir = path("output/quotes")
      FileUtils.mkdir_p(dir)
      file = File.join(dir, "#{display(model).gsub(/[^\w.-]/, "_")}-#{Digest::SHA256.hexdigest(JSON.generate(input))[0, 12]}.json")
      File.write(file, JSON.pretty_generate(input))
      args = ["estimate", "--model", model, "--input-file", file]
      args += ["--pricing-parameters", JSON.generate(pricing)] if pricing
      data = cli(*args)
      quote = { label: label || display(model), model: display(model), quote_id: data["quote_id"], usd: data.dig("amounts", "usd").to_f,
                expires_at: data["expires_at"], input_file: file, at: Time.now.iso8601 }
      raise Error, "estimate returned no quote id for #{quote[:label]}" unless quote[:quote_id]
      File.open(File.join(dir, "quotes.jsonl"), "a") { |f| f.puts(JSON.generate(quote)) }
      logger.info("[evolink] quote #{quote[:label]}: #{quote[:usd]} USD")
      quote
    end

    def wait(task_id)
      task = cli("tasks", "wait", task_id, "--timeout", @timeout.to_s)
      status = task["status"] || task.dig("task", "status")
      raise Error, "EvoLink task #{task_id} ended #{status}: #{(task["error"] || task.dig("task", "error")).to_s[0, 300]}" unless status == "completed"
      remember(task_id, results(task))
      task
    end

    # Upload a local file, cached by bytes until shortly before the returned expiry. Returns a public URL.
    def upload(file, content_type: nil)
      FileUtils.mkdir_p(path("output/uploads"))
      key = Digest::SHA256.hexdigest([Digest::SHA256.file(file).hexdigest, content_type].join(":"))
      cache = path("output/uploads/#{key}.json")
      File.open("#{cache}.lock", File::CREAT | File::RDWR) do |lock|
        lock.flock(File::LOCK_EX)
        if File.file?(cache) && ENV["REFRESH_UPLOAD"] != "1"
          saved = JSON.parse(File.read(cache))
          return saved.fetch("url") unless expiring?(saved["expires_at"])
        end
        data = cli("upload", File.expand_path(file))
        url = data["file_url"] || data.dig("upload", "file_url") || data.dig("data", "file_url") or raise Error, "upload returned no file_url for #{file}"
        write_json(cache, url: url, expires_at: data["expires_at"], upload_id: data["upload_id"], local: File.expand_path(file))
        logger.info("[evolink] uploaded #{File.basename(file)}")
        url
      end
    end

    # Download a generated result (an URL returned by #run) to path through `evolink download`.
    def download(url, file)
      ref = index[url] or raise Error, "No EvoLink task is recorded for #{url}; adopt the task or download it with `evolink download TASK_ID`"
      FileUtils.mkdir_p(File.dirname(file))
      tmp = File.join(File.dirname(file), ".evolink-#{Process.pid}-#{rand(1 << 32)}#{File.extname(file)}")
      cli("download", ref["task_id"], "--output", tmp, "--index", ref["index"].to_s)
      raise Error, "download produced no file for #{ref["task_id"]}" unless File.file?(tmp)
      File.rename(tmp, file)
      update_index(url, "local" => File.expand_path(file))
      logger.info("[evolink] downloaded #{ref["task_id"]}##{ref["index"]} -> #{file}")
      file
    ensure
      FileUtils.rm_f(tmp) if tmp && File.exist?(tmp)
    end

    # Fal-shaped output so the pipeline steps read it unchanged:
    #   images: [{url}], video: {url}, audio: {url}, audios: [{url}], tracks: [{url, track_type, description}]
    def normalize(task)
      list = results(task)
      outputs = Array(task["outputs"] || task.dig("task", "outputs"))
      by_kind = ->(kind) { list.select { |r| r["kind"].to_s == kind } }
      out = { "task_id" => task["task_id"] || task.dig("task", "id"), "results" => list, "charged_usd" => task["charged_usd"] }
      images, videos, audios = by_kind.("image"), by_kind.("video"), by_kind.("audio")
      out["images"] = images.map { |r| { "url" => r["url"] } } if images.any?
      out["video"] = { "url" => videos.first["url"] } if videos.any?
      if audios.any?
        out["audio"] = { "url" => audios.first["url"] }
        out["audios"] = audios.map { |r| { "url" => r["url"] } }
        out["tracks"] = audios.each_with_index.map do |r, i|
          meta = outputs.find { |o| o["audio_url"] == r["url"] } || outputs[i] || {}
          { "url" => r["url"], "track_type" => meta["track_type"], "description" => meta["description"], "duration" => meta["duration"] }
        end
      end
      out
    end

    private

    def results(task) = Array(task["results"] || task.dig("task", "results")).map { |r| r.is_a?(String) ? { "url" => r, "kind" => nil } : r }

    def recover(quote_id)
      data = cli("tasks", "resume", "--quote", quote_id)
      data["task_id"] || data.dig("task", "id")
    rescue CommandError => e
      raise Error, "A quote was saved without a task id (#{quote_id}); recover it with `evolink tasks resume --quote #{quote_id}` " \
                   "or `evolink tasks list --since 2h` before paying again (#{e.message})"
    end

    def check_budget!(usd)
      approval = path("config/approval.json")
      return unless File.file?(approval)
      budget = JSON.parse(File.read(approval, encoding: "UTF-8"))["budget_usd"]
      return unless budget
      spent = spent_usd
      return if spent + usd <= budget.to_f + 1e-9
      raise Error, "Approved budget #{budget} USD would be exceeded (spent #{spent.round(2)} + this quote #{usd.round(2)}); ask the user before continuing"
    end

    def spent_usd
      file = path("output/evolink/ledger.jsonl")
      return 0.0 unless File.file?(file)
      File.readlines(file).sum { |line| row = JSON.parse(line); (row["charged_usd"] || row["usd"]).to_f }
    end

    def ledger(**row)
      FileUtils.mkdir_p(path("output/evolink"))
      File.open(path("output/evolink/ledger.jsonl"), "a") { |f| f.puts(JSON.generate(row.merge(at: Time.now.iso8601))) }
    end

    # Index of generated result URLs -> task/index/local copy, so downloads and stale-input refreshes work by URL.
    def index_path = path("output/evolink/results.json")
    def index = File.file?(index_path) ? JSON.parse(File.read(index_path)) : {}

    def remember(task_id, list)
      FileUtils.mkdir_p(File.dirname(index_path))
      data = index
      list.each_with_index { |r, i| data[r["url"]] ||= { "task_id" => task_id, "index" => i + 1, "at" => Time.now.iso8601 } }
      write_json(index_path, data)
    end

    def update_index(url, fields)
      data = index
      data[url] = data.fetch(url, {}).merge(fields)
      write_json(index_path, data)
    end

    # Generated URLs expire; an older result used as a new input is re-uploaded from its downloaded file (free).
    def refresh_inputs(value)
      case value
      when Hash then value.transform_values { |v| refresh_inputs(v) }
      when Array then value.map { |v| refresh_inputs(v) }
      when String
        ref = value.start_with?("https://") && index[value]
        return value unless ref && ref["local"] && File.file?(ref["local"]) && Time.now - Time.parse(ref["at"]) > RESULT_TTL
        upload(ref["local"])
      else value
      end
    end

    def expiring?(at) = at && Time.parse(at) - Time.now < UPLOAD_MARGIN

    def path(relative) = File.join(@root, relative)

    def write_json(file, value)
      File.write("#{file}.tmp", JSON.pretty_generate(value))
      File.rename("#{file}.tmp", file)
    end

    def read_json(file) = File.file?(file) ? JSON.parse(File.read(file)) : {}

    def cli(*args)
      argv = [@cli, *args, "--json"]
      out, err, status = @runner ? @runner.call(argv) : Open3.capture3(*argv)
      data = begin
        JSON.parse(out.to_s.strip, max_nesting: 200)
      rescue JSON::ParserError
        { "ok" => false, "error" => { "message" => (out.to_s.strip.empty? ? err : out).to_s[0, 500] } }
      end
      raise CommandError.new(args, data) if data["ok"] == false || (status && !status.success? && data["ok"] != true)
      data
    end
  end
end
