require_relative "spec_helper"
RSpec.describe "Paid EvoLink and local finishing", :live do
  it "generates and edits a character, animates with vocals and verifies audio and VFX artifacts" do
    raise "Set LIVE_EVOLINK=1 to authorize four paid model calls" unless ENV["LIVE_EVOLINK"] == "1"
    song = File.expand_path(ENV.fetch("LIVE_SONG"))
    FileUtils.mkdir_p(fixtures)
    client = Evolink::Client.new
    # The paid-test flag is explicit test authorization; production approval is not reused.
    Dir.chdir(fixtures) do
      FileUtils.mkdir_p("docs"); FileUtils.mkdir_p("config")
      File.write("docs/PLAN.md", "Paid test: one image, one edit, one H3 Max 5s 480p, one vocal separation. No rerolls.")
      Workflow::Approval.new.record!("LIVE_EVOLINK=1 supplied by test operator")
      image_model = Evolink::Models::GptImage26.new(client: client)
      generated = image_model.generate(prompt: "Hyper quality polished playful 2D music video character: red cartoon robot singer, expressive face with clear mouth, full body centered, flat green #00B140 background. No text, no extra characters, no green clothing.")
      image = client.download(generated.output.fetch("images").first.fetch("url"), file("identity.png"))
      expect(magick.identify(image)[:w]).to be >= 1920
      edited = Evolink::Models::GptImage26Edit.new(client: client).edit(prompt: "The SAME robot character and style, same flat chroma green. Keep the face clearly visible, raise one hand in an expressive singing pose. Hyper quality polished detail, no text.", image_urls: [generated.output["images"][0]["url"]])
      client.download(edited.output["images"][0]["url"], file("pose.png"))
      input = ff.extract_audio(song, file("song.wav"), seconds: 5)
      input = ff.fit_audio(input, file("padded.wav"), seconds: 5, fade: 0) if ff.duration(input) < 5
      url = client.upload(input)
      # EvoLink has no transcription model; LIVE_LYRICS is kept for the reviewer's listening check.
      stem = Evolink::Models::AudioSeparation.new(client: client).separate(audio_url: url, stems: ["vocals"], source_seconds: ff.duration(input))
      vocals = client.download(stem.output.fetch("vocals").fetch("url"), file("vocals.wav"))
      expect(ff.duration(vocals)).to be_within(0.3).of(5)
      # Harness check only: 480P keeps this paid test cheap (5 s is the H3 Max minimum). Production uses 768P,
      # EvoLink's H3 Max top tier. Never copy this 480P override into production calls.
      animation = Evolink::Models::H3MaxImageToVideo.new(client: client).animate(prompt: "The SAME robot performs the supplied lyric with articulated mouth motion and expressive eyebrow/hand acting, perfect flat green, locked camera, entire face visible. Hyper quality very interesting and fun music video performance, no text.", image_url: edited.output["images"][0]["url"], duration: 5, resolution: "480P", target_audio_url: client.upload(vocals))
      clip = client.download(animation.output.fetch("video").fetch("url"), file("h3.mp4"))
      expect(animation.input[:quality]).to eq("480p")
      expect(ff.summary(clip).dig(:video,:h)).to be >= 470
      expect(ff.duration(clip)).to be_within(0.3).of(5)
      json(file("requests.json"), [generated, edited, stem, animation].map { |r| {task_id: r.request_id, model: r.model, input: r.input} })
      # Key the actual model clip, place at a controlled location, overlay and finish through Swift.
      meta = py.cutout(clip, file("sprites"), "green", frames: 24, scale: 0.3)
      coverage = magick.alpha_coverage(file("sprites/0000.png"))
      expect(coverage).to be_between(0.01,0.95)
      meta["dir"] = file("sprites").delete_prefix("#{RT}/")
      json(file("clips.json"), hero: meta)
      File.write(file("scene.js"), "Anim.sketch({async load(){this.s=await Anim.clip('hero')},draw(t){background('#263b59');this.s.draw(this.s.frame(t*24),240,90,160)}})")
      Media::Anim.new.render(file("scene.js"), file("frames"), width: 320, height: 180, fps: 24, frames: 24, data: {clips: file("clips.json")})
      base = ff.still_plate(image, input, file("plate.mp4"), seconds: 1, w: 320, h: 180)
      ff.overlay_frames(base, file("frames"), file("scene.mp4"), fps: 24)
      name = "live-vfx-#{Process.pid}"; dir = File.join(RT,"prompts",name); FileUtils.mkdir_p(dir)
      File.write(File.join(dir,"cues.yml"), YAML.dump({"source"=>file("scene.mp4"),"out"=>file("finished.mp4"),"cues"=>[{"fx"=>"dark","f"=>12,"dur"=>3,"amt"=>0.8}]}))
      Media::Vfx.new(name).render
      expect(ff.summary(file("finished.mp4")).dig(:video,:frames)).to eq(24)
      ff.frame_index(file("scene.mp4"),12,file("before.png")); ff.frame_index(file("finished.mp4"),12,file("after.png"))
      expect(mean_luma(file("after.png"))).to be < mean_luma(file("before.png")) * 0.5
    end
  end
end
