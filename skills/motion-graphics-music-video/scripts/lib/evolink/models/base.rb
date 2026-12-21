module Evolink
  module Models
    # Display name for a model id in logs, quotes and file names (a wrapper's LABEL when it sets one).
    def self.label_for(model_id)
      klass = constants.map { |c| const_get(c) }.find { |k| k.is_a?(Class) && k < Base && k.endpoint == model_id && k.const_defined?(:LABEL) }
      klass ? klass::LABEL : model_id
    end

    # Base for one EvoLink model (EvoLink adaptation of the original Fal endpoint base).
    # Subclasses set MODEL_ID, KIND (:image/:video/:audio) and DEFAULTS and expose an intention-revealing
    # method (generate / edit / animate / separate / compose). Results keep the original shape: request_id is the EvoLink task id.
    class Base
      Result = Struct.new(:request_id, :input, :output, :model, keyword_init: true)

      def self.endpoint = self::MODEL_ID
      def self.kind = self::KIND
      def self.label = const_defined?(:LABEL) ? self::LABEL : endpoint
      def self.defaults = const_defined?(:DEFAULTS) ? self::DEFAULTS : {}

      attr_reader :client

      def initialize(client: Evolink::Client.new)
        @client = client
      end

      # model_id: lets a wrapper pick a sibling route (for example H3 with or without reference audio).
      def call(model_id: self.class.endpoint, **input)
        input = self.class.defaults.merge(input).compact
        Evolink::Schema.validate!(model_id, input)
        task_id, output = client.run(model_id, input, kind: self.class.kind, pricing: pricing(input), label: label(model_id))
        Result.new(request_id: task_id, input: input, output: output, model: model_id)
      end

      private

      # Declared usage for models billed on actual usage; nil when the request itself fixes the price.
      def pricing(_input) = nil
      def label(model_id) = model_id == self.class.endpoint ? self.class.label : model_id
    end
  end
end
