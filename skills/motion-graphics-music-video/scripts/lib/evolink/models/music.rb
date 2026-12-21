require_relative "base"

module Evolink
  module Models
    # AI music model on EvoLink (original: Fal minimax/music-3). Only used when the user explicitly asks for
    # generated music; the normal skill keeps the user's own song. Custom mode: `style` carries the musical
    # prompt, `prompt` carries the lyrics (instrumental when no lyrics), `duration` is best effort (10–360 s;
    # usually at least about 60 s). Two takes come back; the first is used and the Music step fits it to length.
    class AiMusic < Base
      MODEL_ID = "suno-v6".freeze # the one place in the code where this EvoLink model id is named
      LABEL = "ai-music-model".freeze
      KIND = :audio
      DEFAULTS = { custom_mode: true }.freeze

      def compose(prompt:, lyrics:, duration:, title: "Music video section", seed: nil, **opts)
        words = lyrics.to_s.strip
        call(style: prompt.to_s.strip[0, 1000], prompt: (words unless words.empty?), instrumental: words.empty?,
             title: title[0, 80], duration: duration.ceil.clamp(10, 360), **opts)
      end
    end
  end
end
