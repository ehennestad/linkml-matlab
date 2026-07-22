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
            obj.set(propValues);
        end
    end

    methods (Static, Hidden)
        function names = requiredProperties()
            names = ["Id"];
        end

        function map = slotInfo()
            map = struct();
            map.Id = struct("slot", "id", "multivalued", false, "reference", false);
            map.Count = struct("slot", "count", "multivalued", false, "reference", false);
            map.Tags = struct("slot", "tags", "multivalued", true, "reference", false);
        end

        function name = identifierProperty()
            name = "Id";
        end
    end
end
