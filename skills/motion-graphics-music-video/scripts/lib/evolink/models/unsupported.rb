require_relative "base"

module Evolink
  module Models
    # Original Fal models with no EvoLink counterpart (checked with `evolink models search`, 2026-12-20).
    # Kept as named classes so callers fail with a clear next step instead of a NameError.
    class Whisper < Base
      MODEL_ID = "none:transcription".freeze
      KIND = :audio
      MESSAGE = "EvoLink has no transcription model. Put full-song word timings in audio/words.json " \
                "(a local Whisper run or hand-corrected lyrics) and use anim:prepare[audio/words.json] / anim:overlay.".freeze

      def transcribe(**) = raise(Evolink::Unsupported, MESSAGE)
    end

    class StableAudioSfx < Base
      MODEL_ID = "none:sound-effects".freeze
      KIND = :audio
      MESSAGE = "EvoLink has no sound-effect model. Use `tone:` sounds in sfx.yml or place your own WAV files " \
                "at output/<SFX>/sounds/<name>.wav before sfx:mix.".freeze

      def generate(**) = raise(Evolink::Unsupported, MESSAGE)
    end
  end
end
