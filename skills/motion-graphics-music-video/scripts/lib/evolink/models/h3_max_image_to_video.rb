require_relative "base"

module Evolink
  module Models
    # MiniMax H3 Max on EvoLink (original: Fal minimax/h3-max/image-to-video with target_audio_url).
    # EvoLink's H3 Max image-to-video takes no audio, so a clip with a vocal goes to the H3 Max
    # reference-to-video route: the keyframe is Image 1 and the vocal is Audio 1 (reference audio is not billed).
    # That route treats the keyframe as a reference, not a pinned first frame; review placement and lip sync.
    # EvoLink's H3 Max tops out at 768p (no 1080P); VIDEO_RES=2K uses the non-Max H3 routes, which offer 2k.
    class H3MaxImageToVideo < Base
      MODEL_ID = "minimax-h3-max-image-to-video".freeze
      KIND = :video
      ROUTES = {
        max: { frames: "minimax-h3-max-image-to-video", audio: "minimax-h3-max-reference-to-video" },
        standard: { frames: "minimax-h3-image-to-video", audio: "minimax-h3-reference-to-video" }
      }.freeze
      QUALITY = { "768P" => [:max, "768p"], "480P" => [:max, "480p"], "2K" => [:standard, "2k"] }.freeze
      AUDIO_PREAMBLE = "Image 1 is the character's starting frame and identity; keep its framing, scale, style and flat background. " \
                       "Audio 1 is the vocal this character performs: match mouth, jaw and breathing to Audio 1 and keep the mouth closed in its pauses. ".freeze
      END_IMAGE_NOTE = "Image 2 is the pose to finish on. ".freeze

      def self.route(resolution, audio:)
        tier, quality = QUALITY.fetch(resolution.to_s.upcase) do
          raise ArgumentError, "VIDEO_RES=#{resolution} is not offered by EvoLink H3; use 768P (H3 Max top tier), 480P or 2K (H3)"
        end
        [ROUTES.fetch(tier).fetch(audio ? :audio : :frames), quality]
      end

      def animate(prompt:, image_url:, duration:, target_audio_url: nil, end_image_url: nil, resolution: "768P", seed: nil, **opts)
        model_id, quality = self.class.route(resolution, audio: target_audio_url)
        if target_audio_url
          call(model_id: model_id, prompt: "#{AUDIO_PREAMBLE}#{END_IMAGE_NOTE if end_image_url}#{prompt}",
               image_urls: [image_url, end_image_url].compact, audio_urls: [target_audio_url],
               duration: duration, quality: quality, aspect_ratio: "16:9", **opts)
        else
          call(model_id: model_id, prompt: prompt, image_start: image_url, image_end: end_image_url,
               duration: duration, quality: quality, **opts)
        end
      end
    end
  end
end
