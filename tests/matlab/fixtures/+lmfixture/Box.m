classdef Box < linkml_runtime.Base
    %BOX Hand-written fixture with a nested object slot, for runtime tests.

    properties
        id (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        label (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        items (1, :) lmfixture.Item = lmfixture.Item.empty(1, 0)
    end

    properties (Constant, Hidden)
        RequiredProperties = ["id"]
    end

    methods
        function obj = Box(varargin)
            obj = obj@linkml_runtime.Base(varargin{:});
        end
    end
end
