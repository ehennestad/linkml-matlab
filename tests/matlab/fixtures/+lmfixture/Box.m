classdef Box < linkml_runtime.Base
    %BOX Hand-written fixture with a nested object slot, for runtime tests.

    properties
        Id (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        Label (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        Items (1, :) lmfixture.Item = lmfixture.Item.empty(1, 0)
    end

    methods
        function obj = Box(propValues)
            arguments
                propValues.?lmfixture.Box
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
                "Label", "label", ...
                "Items", "items");
        end
    end
end
