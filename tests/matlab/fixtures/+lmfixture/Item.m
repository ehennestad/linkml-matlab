classdef Item < linkml_runtime.Base
    %ITEM Hand-written fixture mimicking generated output, for runtime tests.

    properties
        id (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        count (1, :) int64 {mustBeScalarOrEmpty} = int64.empty(1, 0)
        tags (1, :) string = string.empty(1, 0)
    end

    properties (Constant, Hidden)
        RequiredProperties = ["id"]
    end

    methods
        function obj = Item(varargin)
            obj = obj@linkml_runtime.Base(varargin{:});
        end
    end
end
