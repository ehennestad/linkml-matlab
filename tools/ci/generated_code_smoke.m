function generated_code_smoke()
    %GENERATED_CODE_SMOKE CI smoke test exercising freshly generated packages.
    %   Expects the personinfo and refs test schemas to be generated into a
    %   folder that is already on the MATLAB path (see test-code.yml). This
    %   catches class-definition errors that only surface when MATLAB loads
    %   generated output, which the Python test suite cannot detect.

    % Handle-style personinfo: mixin inheritance and JSON round-trip.
    p = personinfo.Person(Id="P:1", Name="Ada", Aliases="Lovelace", ...
        Pets=personinfo.Pet(Id="X:1", Name="Rex", Species="dog"));
    assert(isa(p, 'personinfo.HasAliases'), "Mixin inheritance failed.")
    back = personinfo.Person.fromJson(p.toJson());
    assert(back.Name == "Ada" && back.Pets(1).Species == "dog", ...
        "personinfo JSON round-trip failed.")

    % Identifier references resolve to the same handles on load.
    alice = refs.Person(Id="P:1", Name="Alice");
    bob = refs.Person(Id="P:2", Name="Bob");
    alice.BestFriend = bob;
    registry = refs.Registry(People=[alice bob]);
    loaded = refs.Registry.fromJson(registry.toJson());
    assert(loaded.People(1).BestFriend == loaded.People(2), ...
        "Reference resolution failed.")

    disp("Generated-code smoke test passed.")
end
