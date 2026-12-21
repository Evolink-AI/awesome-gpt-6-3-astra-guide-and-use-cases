require_relative "spec_helper"

RSpec.describe "Sunburst 2.6 requests", :core do
  [
    [Evolink::Models::GptImage26, :generate, "text-to-image", {}],
    [Evolink::Models::GptImage26Edit, :edit, "edit", {image_urls: ["https://files.test/identity.png"]}]
  ].each do |model, method, route, references|
    it "sends #{route} to gpt-image-2.6-sunburst with high rendering and planning defaults" do
      with_workspace do
        approve
        fake = FakeEvolink.new(results: [{"url" => "https://files.test/output.png", "kind" => "image"}])
        adapter = model.new(client: fake_client(fake))
        result = adapter.public_send(method, prompt: "Professor character", **references)
        expect(result.output.fetch("images").first.fetch("url")).to eq("https://files.test/output.png")
        quoted = ->(i) { argv = fake.calls.select { |a| a[1] == "estimate" }.fetch(i); [argv, JSON.parse(File.read(argv[argv.index("--input-file") + 1]))] }
        argv, body = quoted.call(0)
        expect(argv).to include("--model", "gpt-image-2.6-sunburst", "--pricing-parameters")
        expect(body).to include("quality" => "high", "complexity" => "high", "output_format" => "png", "n" => 1, "size" => "2752x1536",
                                **references.transform_keys(&:to_s))
        # Explicit user choices must survive the defaults and use a distinct receipt.
        adapter.public_send(method, prompt: "Professor character", quality: "medium", complexity: "low", size: "1024x1024", **references)
        _, second = quoted.call(1)
        expect(second).to include("quality" => "medium", "complexity" => "low", "size" => "1024x1024")
        expect(fake.commands.count { |c| c == "generate image" }).to eq(2)
      end
    end
  end
end
