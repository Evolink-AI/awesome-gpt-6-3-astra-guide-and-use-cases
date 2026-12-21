require_relative "base"

module Evolink
  module Models
    # Nano Banana 2 on EvoLink (original: Fal fal-ai/nano-banana-2 and /edit; used only by the RefTorn step).
    # nano-banana-2-beta is the same model generation as the original, takes the same 2K output and
    # image_urls editing, and is billed per request. Fal's seed/output_format/num_images have no field here.
    class NanoBanana2 < Base
      MODEL_ID = "nano-banana-2-beta".freeze
      KIND = :image
      DEFAULTS = { quality: "2K" }.freeze

      def generate(prompt:, aspect_ratio: "16:9", seed: nil, **opts)
        call(prompt: prompt, size: aspect_ratio, **opts)
      end
    end

    class NanoBanana2Edit < NanoBanana2
      def edit(prompt:, image_urls:, aspect_ratio: "auto", seed: nil, **opts)
        call(prompt: prompt, image_urls: Array(image_urls), size: aspect_ratio, **opts)
      end
    end
  end
end
