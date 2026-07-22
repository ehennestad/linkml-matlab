classdef Box < linkml_runtime.Base
    %BOX Hand-written fixture with nested and reference slots, for runtime
    %   tests. Items is inlined; FavoriteItem is a non-inlined reference
    %   serialized as the referenced Item's identifier.

    properties
        Id (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        Label (1, :) string {mustBeScalarOrEmpty} = string.empty(1, 0)
        Items (1, :) lmfixture.Item = lmfixture.Item.empty(1, 0)
        FavoriteItem (1, :) lmfixture.Item {mustBeScalarOrEmpty} = lmfixture.Item.empty(1, 0)
    end

    methods
        function obj = Box(propValues)
            arguments
                propValues.?lmfixture.Box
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
            map.Label = struct("slot", "label", "multivalued", false, "reference", false);
            map.Items = struct("slot", "items", "multivalued", true, "reference", false);
            map.FavoriteItem = struct("slot", "favorite_item", "multivalued", false, "reference", true);
        end

        function name = identifierProperty()
            name = "Id";
        end
    end
end
