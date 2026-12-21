require "json"
require "open3"
require "fileutils"

module Evolink
  # Input schemas for the EvoLink models this toolkit calls (replaces the original Fal OpenAPI fetcher).
  # `schema:fetch` saves `evolink models schema <id>` output under specs/; otherwise the bundled snapshot
  # (lib/evolink/schemas.json, read 2026-12-20) is used. Models whose schema the CLI does not publish
  # keep the snapshot taken from the EvoLink OpenAPI documents.
  class Schema
    SNAPSHOT = File.join(__dir__, "schemas.json")

    def self.spec_path(model, dir: "specs") = File.join(dir, "#{Evolink::Models.label_for(model).gsub(/[^\w.-]/, "_")}.json")
    def self.snapshot = @snapshot ||= JSON.parse(File.read(SNAPSHOT)).fetch("models")

    # Fetch a fresh schema through the CLI (free). Returns the saved path, or nil when the CLI publishes none.
    def self.fetch(model, dir: "specs", cli: ENV.fetch("EVOLINK_CLI", "evolink"))
      out, _err, _status = Open3.capture3(cli, "models", "schema", model, "--json")
      data = JSON.parse(out) rescue {}
      return nil unless data["ok"] && data["input_schema"]
      FileUtils.mkdir_p(dir)
      File.write(spec_path(model, dir: dir), JSON.pretty_generate(data))
      spec_path(model, dir: dir)
    end

    def self.load(model, dir: "specs")
      path = spec_path(model, dir: dir)
      if File.file?(path)
        s = JSON.parse(File.read(path)).fetch("input_schema")
        return { "required" => Array(s["required"]), "properties" => s.fetch("properties", {}) }
      end
      snapshot.fetch(model) { raise ArgumentError, "No input schema known for #{model}; run schema:fetch" }
    end

    def self.validate!(model, input, dir: "specs")
      schema = load(model, dir: dir)
      props = schema.fetch("properties")
      missing = Array(schema["required"]).map(&:to_sym) - input.keys.map(&:to_sym)
      raise ArgumentError, "#{model}: missing #{missing.join(", ")}" if missing.any?
      input.each do |key, value|
        prop = props[key.to_s] or raise ArgumentError, "#{model}: unknown param #{key}"
        if prop["enum"] && !prop["enum"].include?(value)
          raise ArgumentError, "#{model}: #{key}=#{value.inspect} not in #{prop["enum"].inspect}"
        end
        raise ArgumentError, "#{model}: #{key} < #{prop["minimum"]}" if prop["minimum"] && value.is_a?(Numeric) && value < prop["minimum"]
        raise ArgumentError, "#{model}: #{key} > #{prop["maximum"]}" if prop["maximum"] && value.is_a?(Numeric) && value > prop["maximum"]
        raise ArgumentError, "#{model}: #{key} must be an integer" if prop["type"] == "integer" && !value.is_a?(Integer)
        raise ArgumentError, "#{model}: #{key} has more than #{prop["maxItems"]} items" if prop["maxItems"] && value.is_a?(Array) && value.size > prop["maxItems"]
      end
      true
    end

    # Human-readable summary (schema:summary).
    def self.summary(model, dir: "specs")
      schema = load(model, dir: dir)
      lines = ["# #{Evolink::Models.label_for(model)}"]
      schema.fetch("properties").each do |name, prop|
        enum = prop["enum"] ? " enum=#{prop["enum"].inspect}" : ""
        dflt = prop.key?("default") ? " default=#{prop["default"].inspect}" : ""
        range = [prop["minimum"] && "min=#{prop["minimum"]}", prop["maximum"] && "max=#{prop["maximum"]}"].compact.join(" ")
        lines << "- #{name}#{schema["required"].include?(name) ? "*" : ""} (#{prop["type"]})#{enum}#{dflt} #{range}".rstrip
      end
      lines.join("\n")
    end
  end
end
