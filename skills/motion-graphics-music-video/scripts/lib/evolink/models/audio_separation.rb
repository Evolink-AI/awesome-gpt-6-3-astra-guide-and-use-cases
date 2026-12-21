require_relative "base"

module Evolink
  module Models
    # Seed Audio 1.5 audio separation on EvoLink (original: Fal fal-ai/demucs, htdemucs_ft).
    # Not the same tool: Demucs returns fixed stems; this model splits by a written instruction and returns
    # one track per requested part (track_type such as speaker / sfx / bgm). The prompt below asks for the
    # requested stems in order plus one track with everything else. Local Demucs remains available (STEMS=local).
    class AudioSeparation < Base
      MODEL_ID = "seed-audio-1.5-audio-separation".freeze
      KIND = :audio
      DEFAULTS = { format: "wav", sample_rate: 44_100 }.freeze
      PARTS = {
        "vocals" => "only the sung lead and backing vocals",
        "drums" => "only the drums and percussion",
        "bass" => "only the bass",
        "other" => "every remaining instrument"
      }.freeze
      MAX_TRACKS = 6

      def self.prompt(stems)
        parts = stems.map { |s| PARTS.fetch(s) { "only the #{s}" } }
        parts << "everything else in the mix" unless stems.include?("other")
        lines = parts.each_with_index.map { |p, i| "track #{i + 1}: #{p}" }
        "Split this song into #{parts.size} tracks, in this order. #{lines.join("; ")}. Keep timing identical to the source."
      end

      # Returns a Result whose output maps each requested stem name to {url}, like the original Demucs output.
      def separate(audio_url:, stems: %w[vocals], source_seconds: nil, **opts)
        @source_seconds = source_seconds
        result = call(prompt: self.class.prompt(stems), audio_urls: [audio_url], **opts)
        tracks = Array(result.output["tracks"])
        stems.each_with_index { |s, i| result.output[s] = { "url" => tracks.fetch(i).fetch("url") } if tracks[i] }
        result.output["rest"] = { "url" => tracks[stems.size]["url"] } if tracks[stems.size]
        result
      end

      private

      # EvoLink reserves source seconds x 6 tracks at submission and settles on the real track count.
      def pricing(_input) = @source_seconds && { duration_seconds: (@source_seconds.ceil * MAX_TRACKS) }
    end
  end
end
