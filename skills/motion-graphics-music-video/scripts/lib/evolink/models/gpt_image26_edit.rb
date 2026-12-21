require_relative "gpt_image26"

module Evolink
  module Models
    # GPT Image 2.6 Sunburst editing — new frames of an existing character (keyframes).
    # EvoLink uses the same model id; image_urls switches it to editing.
    class GptImage26Edit < GptImage26
      def edit(prompt:, image_urls:, aspect_ratio: "16:9", **opts)
        call(prompt: prompt, image_urls: Array(image_urls), size: SIZES.fetch(aspect_ratio), **opts)
      end
    end
  end
end
