require_relative "spec_helper"

# EvoLink adaptation contracts: model ids, request bodies against the model schemas, and quote-only runs.
RSpec.describe "EvoLink model mapping and quotes", :core do
  # A client that records the would-be request and returns canned output, so every wrapper's body is checked.
  class CapturingClient
    attr_reader :requests
    def initialize(output = {}) = (@requests, @output = [], output)
    def run(model, input, kind:, pricing: nil, label: nil)
      @requests << {model: model, input: input, kind: kind, pricing: pricing, label: label}
      ["task-#{@requests.size}", @output]
    end
  end

  def schema_ok!(request)
    schema = Evolink::Schema.load(request[:model])
    keys = request[:input].keys.map(&:to_s)
    expect(keys - schema["properties"].keys).to be_empty, "#{request[:model]} got unknown fields #{keys - schema["properties"].keys}"
    expect(schema["required"] - keys).to be_empty
    expect(Evolink::Schema.validate!(request[:model], request[:input])).to be(true)
  end

  it "maps each original model to its EvoLink model id and kind" do
    expect(Evolink::Models::GptImage26.endpoint).to eq("gpt-image-2.6-sunburst")
    expect(Evolink::Models::GptImage26Edit.endpoint).to eq("gpt-image-2.6-sunburst")
    expect(Evolink::Models::NanoBanana2.endpoint).to eq("nano-banana-2-beta")
    expect(Evolink::Models::NanoBanana2Edit.endpoint).to eq("nano-banana-2-beta")
    expect(Evolink::Models::H3MaxImageToVideo.endpoint).to eq("minimax-h3-max-image-to-video")
    expect(Evolink::Models::AudioSeparation.endpoint).to eq("seed-audio-1.5-audio-separation")
    expect(Evolink::Models::AiMusic.endpoint).to eq(Evolink::Models::AiMusic::MODEL_ID)
    expect(Evolink::Models::AiMusic.label).to eq("ai-music-model")
    expect(Evolink::Models::H3MaxImageToVideo.route("768P", audio: false)).to eq(["minimax-h3-max-image-to-video", "768p"])
    expect(Evolink::Models::H3MaxImageToVideo.route("768P", audio: true)).to eq(["minimax-h3-max-reference-to-video", "768p"])
    expect(Evolink::Models::H3MaxImageToVideo.route("2K", audio: false)).to eq(["minimax-h3-image-to-video", "2k"])
    expect(Evolink::Models::H3MaxImageToVideo.route("2K", audio: true)).to eq(["minimax-h3-reference-to-video", "2k"])
    expect { Evolink::Models::H3MaxImageToVideo.route("1080P", audio: false) }.to raise_error(ArgumentError, /768P/)
    %i[image video audio].each { |k| expect([Evolink::Models::GptImage26, Evolink::Models::H3MaxImageToVideo, Evolink::Models::AudioSeparation].map(&:kind)).to include(k) }
  end

  it "keeps the model id of the AI music model in one constant" do
    sources = Dir[File.join(RT, "lib", "**", "*.rb")].select { |f| File.read(f).include?(Evolink::Models::AiMusic::MODEL_ID) }
    expect(sources.map { |f| File.basename(f) }).to eq(["music.rb"])
  end

  it "builds request bodies that fit the EvoLink schemas for every wrapper" do
    client = CapturingClient.new({"images" => [{"url" => "https://files.test/i.png"}], "tracks" => [{"url" => "https://files.test/v.wav"}, {"url" => "https://files.test/r.wav"}]})
    m = Evolink::Models
    m::GptImage26.new(client: client).generate(prompt: "sheet", seed: 7)
    m::GptImage26Edit.new(client: client).edit(prompt: "pose", image_urls: ["https://files.test/a.png"])
    m::NanoBanana2.new(client: client).generate(prompt: "x", seed: 3)
    m::NanoBanana2Edit.new(client: client).edit(prompt: "torn", image_urls: ["https://files.test/a.png"], seed: 3)
    m::H3MaxImageToVideo.new(client: client).animate(prompt: "sing", image_url: "https://files.test/a.png", end_image_url: "https://files.test/b.png", duration: 6, seed: 1)
    m::H3MaxImageToVideo.new(client: client).animate(prompt: "sing", image_url: "https://files.test/a.png", target_audio_url: "https://files.test/v.wav", duration: 5)
    m::H3MaxImageToVideo.new(client: client).animate(prompt: "sing", image_url: "https://files.test/a.png", duration: 4, resolution: "2K")
    stems = m::AudioSeparation.new(client: client).separate(audio_url: "https://files.test/song.wav", stems: %w[vocals], source_seconds: 181.2)
    m::AiMusic.new(client: client).compose(prompt: "synth pop, female vocal", lyrics: "I want to dance", duration: 12.5)
    m::AiMusic.new(client: client).compose(prompt: "ambient", lyrics: "", duration: 400)
    client.requests.each { |r| schema_ok!(r) }
    models = client.requests.map { |r| r[:model] }
    expect(models).to eq(%w[gpt-image-2.6-sunburst gpt-image-2.6-sunburst nano-banana-2-beta nano-banana-2-beta
                            minimax-h3-max-image-to-video minimax-h3-max-reference-to-video minimax-h3-image-to-video
                            seed-audio-1.5-audio-separation] + [m::AiMusic::MODEL_ID] * 2)
    i2v, ref = client.requests[4][:input], client.requests[5][:input]
    expect(i2v).to include(image_start: "https://files.test/a.png", image_end: "https://files.test/b.png", quality: "768p", duration: 6)
    expect(ref).to include(image_urls: ["https://files.test/a.png"], audio_urls: ["https://files.test/v.wav"], aspect_ratio: "16:9")
    expect(ref[:prompt]).to start_with("Image 1").and include("Audio 1")
    expect(client.requests[0][:pricing]).to include(image_output_tokens: 17_000)
    expect(client.requests[1][:pricing]).to include(image_input_tokens: 6_000)
    expect(client.requests[7][:pricing]).to eq(duration_seconds: 182 * 6)
    expect(client.requests[7][:input][:prompt]).to include("2 tracks", "track 1: only the sung lead and backing vocals")
    expect(stems.output.fetch("vocals").fetch("url")).to eq("https://files.test/v.wav")
    expect(client.requests[8][:input]).to include(custom_mode: true, instrumental: false, prompt: "I want to dance", duration: 13)
    expect(client.requests[9][:input]).to include(instrumental: true, duration: 360)
    expect(client.requests[9][:input]).not_to have_key(:prompt)
    expect(client.requests[8][:label]).to eq("ai-music-model")
  end

  it "quotes without generating in a dry run, even before plan approval" do
    with_workspace do
      fake = FakeEvolink.new(usd: "0.38")
      client = fake_client(fake, dry_run: true)
      expect { Evolink::Models::H3MaxImageToVideo.new(client: client).animate(prompt: "x", image_url: "https://files.test/a.png", duration: 5) }
        .to raise_error(Evolink::DryRun) { |e| expect(e.quote).to include(usd: 0.38, model: "minimax-h3-max-image-to-video") }
      expect(fake.commands).to eq(["estimate --model"])
      expect(fake.commands.grep(/generate/)).to be_empty
      expect(File.readlines("output/quotes/quotes.jsonl").size).to eq(1)
      expect(Dir["output/requests/*.json"]).to be_empty
    end
  end

  it "summarizes a planned batch with free quotes only" do
    with_workspace do
      json("config/quote_plan.json", [
        {label: "identity sheets", model: "gpt-image-2.6-sunburst", count: 4, input: {prompt: "x", quality: "high"}, pricing_parameters: {image_output_tokens: 17_000}},
        {label: "H3 clips", model: "minimax-h3-max-image-to-video", count: 3, input: {prompt: "x", image_start: "https://files.test/a.png", duration: 5}}
      ])
      fake = FakeEvolink.new(usd: "0.5")
      allow(Evolink::Client).to receive(:new).and_return(fake_client(fake))
      plan = Toolkit::Operations.new.quote_plan("config/quote_plan.json")
      expect(plan[:lines].map { |l| l[:usd] }).to eq([2.0, 1.5])
      expect(plan[:total_usd]).to eq(3.5)
      expect(fake.commands.uniq).to eq(["estimate --model"])
    end
  end

  it "refuses a quote that would exceed the approved budget" do
    with_workspace do
      FileUtils.mkdir_p("docs"); File.write("docs/PLAN.md", "Budgeted plan")
      ENV["BUDGET_USD"] = "1"
      Workflow::Approval.new.record!("Approved within 1 USD")
      fake = FakeEvolink.new(usd: "1.5")
      expect { fake_client(fake).run("minimax-h3-max-image-to-video", {prompt: "x"}, kind: :video) }.to raise_error(Evolink::Error, /budget/)
      expect(fake.commands.grep(/generate/)).to be_empty
    end
  end

  it "fails clearly for original models with no EvoLink counterpart" do
    expect { Evolink::Models::Whisper.new(client: double).transcribe(audio_url: "x") }.to raise_error(Evolink::Unsupported, /words\.json/)
    expect { Evolink::Models::StableAudioSfx.new(client: double).generate(prompt: "pop") }.to raise_error(Evolink::Unsupported, /tone/)
  end

  it "re-uploads an expired generated result before reusing it as an input" do
    with_workspace do
      approve
      fake = FakeEvolink.new
      client = fake_client(fake)
      _, out = client.run("gpt-image-2.6-sunburst", {prompt: "identity"}, kind: :image)
      url = out["images"].first["url"]
      client.download(url, "identity.png")
      index = JSON.parse(File.read("output/evolink/results.json"))
      index[url]["at"] = (Time.now - 2 * 86_400).iso8601
      File.write("output/evolink/results.json", JSON.generate(index))
      client.run("gpt-image-2.6-sunburst", {prompt: "pose", image_urls: [url]}, kind: :image)
      quoted = JSON.parse(File.read(fake.calls.select { |a| a[1] == "estimate" }.last.then { |a| a[a.index("--input-file") + 1] }))
      expect(quoted["image_urls"]).to eq(["https://files.test/up/identity.png"])
    end
  end
end
