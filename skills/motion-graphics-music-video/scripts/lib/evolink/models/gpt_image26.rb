require_relative "base"

module Evolink
  module Models
    # GPT Image 2.6 Sunburst on EvoLink (original: Fal openai/gpt-image-2.6/sunburst/text-to-image).
    # Fal's reasoning_effort maps to EvoLink's `complexity` (planning depth before rendering); image_size -> size "WxH".
    class GptImage26 < Base
      MODEL_ID = "gpt-image-2.6-sunburst".freeze
      KIND = :image
      DEFAULTS = { quality: "high", complexity: "high", output_format: "png", n: 1 }.freeze
      # Explicit size (multiples of 16, inside EvoLink's 0.65–8.29 MP budget), unchanged from the original 2K frame.
      SIZES = { "16:9" => "2752x1536" }.freeze
      # Billed on actual tokens; `evolink estimate` needs declared usage. Assumption for a high-quality
      # 2752x1536 frame (OpenAI's high 1536x1024 table value scaled by area); the ledger records the real charge.
      USAGE = { text_input_tokens: 500, image_output_tokens: 17_000 }.freeze
      INPUT_IMAGE_TOKENS = 6_000

      # Same signature as before; this model has no seed parameter.
      def generate(prompt:, aspect_ratio: "16:9", seed: nil, **opts)
        call(prompt: prompt, size: SIZES.fetch(aspect_ratio), **opts)
      end

      private

      def pricing(input)
        refs = Array(input[:image_urls]).size
        refs.zero? ? USAGE : USAGE.merge(image_input_tokens: INPUT_IMAGE_TOKENS * refs)
      end
    end
  end
end
