classdef Item < linkml_runtime.Base
    %ITEM Hand-written fixture mimicking generated output, for runtime tests.

    properties
        Id (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        Count (1, :) int64 {mustBeScalarOrEmpty} = int64.empty(1, 0)
        Tags (1, :) string = string.empty(1, 0)
    end

    methods
        function obj = Item(propValues)
            arguments
                propValues.?lmfixture.Item
            end
            obj = obj@linkml_runtime.Base();
            obj.set(propValues);
        end
    end

    methods (Static, Hidden)
        function names = requiredProperties()
            names = ["Id"];
        end

        function map = slotNames()
            map = struct( ...
                "Id", "id", ...
                "Count", "count", ...
                "Tags", "tags");
        end
    end
end
