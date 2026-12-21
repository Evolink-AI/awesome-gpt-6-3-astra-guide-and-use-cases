require "rspec"
require "tmpdir"
require "fileutils"
require "json"
require "yaml"
require "rbconfig"
require "open3"
require "digest"
require_relative "../lib/mv_gen"
require_relative "../lib/toolkit/operations"
RT = File.expand_path("..", __dir__)
SKILL = File.file?(File.expand_path("../SKILL.md", RT)) ? File.expand_path("..", RT) : File.join(RT, ".skill")
ENTRY = File.join(RT, "mv.rb")
# A stand-in for the `evolink` CLI: records every argv and answers like CLI 0.9.0 --json, without network.
class FakeEvolink
  Status = Struct.new(:code) { def success? = code.zero? }
  attr_reader :calls
  def initialize(results: [{"url" => "https://files.test/out.png", "kind" => "image"}], usd: "0.5", charged: 0.48, on_download: nil)
    @results, @usd, @charged, @on_download, @calls, @tasks = results, usd, charged, on_download, [], 0
  end
  def commands = @calls.map { |argv| argv[1, 2].join(" ") }
  def call(argv)
    @calls << argv
    cmd = argv[1]
    body = case cmd
           when "estimate" then {"ok" => true, "quote_id" => "quote-#{@calls.size}", "amounts" => {"usd" => @usd}, "expires_at" => "2099-01-01T00:00:00Z"}
           when "generate" then @tasks += 1; {"ok" => true, "task_id" => "task-#{@tasks}"}
           when "tasks" then {"ok" => true, "task_id" => argv[3], "status" => "completed", "results" => @results, "charged_usd" => @charged}
           when "upload" then {"ok" => true, "file_url" => "https://files.test/up/#{File.basename(argv[2])}", "expires_at" => "2099-01-01T00:00:00+00:00", "upload_id" => "u1"}
           when "download"
             out = argv[argv.index("--output") + 1]
             @on_download ? @on_download.call(argv[2], Integer(argv[argv.index("--index") + 1]), out) : File.write(out, "bytes of #{argv[2]}")
             {"ok" => true, "path" => out}
           else {"ok" => false, "error" => {"code" => "unexpected", "message" => argv.join(" ")}}
           end
    [JSON.generate(body), "", Status.new(body["ok"] ? 0 : 1)]
  end
end
module Fixtures
  def ff = @ff ||= Media::FFmpeg.new
  def py = @py ||= Media::Python.new
  def magick = @magick ||= Media::ImageMagick.new
  def fixtures
    @fixtures ||= FileUtils.mkdir_p(File.join(RT, "tmp", "rspec-#{Process.pid}-#{object_id}")).first
  end
  def file(name) = File.join(fixtures, name)
  def json(path, value)
    FileUtils.mkdir_p(File.dirname(path)); File.write(path, JSON.pretty_generate(value))
  end
  def tone(path = file("song.wav"), duration: 2)
    # Half a second of final silence makes detection and pause tests observable.
    ff.run("ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=700:sample_rate=44100:duration=#{duration - 0.5}", "-af", "apad=whole_dur=#{duration}", "-t", duration, "-ac", "2", "-c:a", "pcm_s16le", path)
    path
  end
  def character(path = file("character.png"), width: 320, height: 180)
    magick.run("magick", "-size", "#{width}x#{height}", "xc:#00B140", "-fill", "#e02040", "-draw", "rectangle #{width * 0.4},#{height * 0.2} #{width * 0.6},#{height * 0.8}", path)
    path
  end
  def video(path = file("clip.mp4"), image: character, audio: tone, seconds: 2)
    ff.still_plate(image, audio, path, seconds: seconds, fps: 24, w: 320, h: 180)
  end
  def pixels(path)
    magick.run("magick", path, "-depth", "8", "rgba:-", quiet: true).bytes.each_slice(4).to_a
  end
  def mean_luma(path)
    magick.run("magick", path, "-colorspace", "gray", "-format", "%[fx:mean]", "info:", quiet: true).to_f
  end
  def approve
    FileUtils.mkdir_p("docs"); FileUtils.mkdir_p("config")
    File.write("docs/PLAN.md", "Synthetic test plan: local fixture media, no paid requests.\n")
    Workflow::Approval.new.record!("RSpec fixture approval; mocked network only")
  end
  def with_workspace
    Dir.mktmpdir("mv-spec-") { |dir| Dir.chdir(dir) { yield dir } }
  end
  def cli(*args, env: {})
    Open3.capture3(env, RbConfig.ruby, ENTRY, *args)
  end
  def fake_client(fake = FakeEvolink.new, **opts)
    Evolink::Client.new(runner: fake, logger: Logger.new(File::NULL), **opts)
  end
end
RSpec.configure do |c|
  c.include Fixtures
  c.order = :defined
  c.before do
    @saved_env = ENV.to_h
    %w[RUN ONLY FORCE RECUT NEW_REQUEST VIDEO_RES].each { |k| ENV.delete(k) }
  end
  c.after do
    ENV.replace(@saved_env)
  end
  c.before(:suite) do
    Dir.chdir(RT)
    FileUtils.mkdir_p("tmp")
  end
end
