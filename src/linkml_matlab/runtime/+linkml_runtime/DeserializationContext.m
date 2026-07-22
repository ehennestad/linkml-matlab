classdef DeserializationContext < handle
    %DESERIALIZATIONCONTEXT Shared state for one fromStruct/fromJson call.
    %   Registry maps identifier strings to decoded objects; Pending holds
    %   reference-slot assignments deferred until the whole document is
    %   decoded. Internal to the linkml-matlab runtime.
    %
    %   Always a handle class, even in value-style packages: it is decode
    %   machinery, not part of the generated object model.

    properties
        % Maps identifier (char) -> decoded object.
        Registry containers.Map
        % Deferred reference assignments: Object, Property, Ids.
        Pending (1, :) struct = struct( ...
            "Object", {}, "Property", {}, "Ids", {})
    end

    methods
        function obj = DeserializationContext()
            obj.Registry = containers.Map('KeyType', 'char', 'ValueType', 'any');
        end
    end
end
