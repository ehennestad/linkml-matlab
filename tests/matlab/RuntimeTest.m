classdef RuntimeTest < matlab.unittest.TestCase
    %RUNTIMETEST MATLAB-side tests for the linkml-matlab embedded runtime.
    %   Run from this folder:  results = runtests;

    methods (TestClassSetup)
        function addPaths(testCase)
            here = fileparts(mfilename('fullpath'));
            runtimeDir = fullfile(here, '..', '..', 'src', 'linkml_matlab', 'runtime');
            fixtureDir = fullfile(here, 'fixtures');
            testCase.applyFixture( ...
                matlab.unittest.fixtures.PathFixture({runtimeDir, fixtureDir}));
        end
    end

    methods (Test)
        function constructWithNameValuePairs(testCase)
            item = lmfixture.Item("id", "I:1", "count", 3, "tags", ["a" "b"]);
            testCase.verifyEqual(item.id, "I:1");
            testCase.verifyEqual(item.count, int64(3));
            testCase.verifyEqual(item.tags, ["a" "b"]);
        end

        function oddArgumentsError(testCase)
            testCase.verifyError( ...
                @() lmfixture.Item("id"), "linkml:InvalidArguments");
        end

        function validateRequired(testCase)
            item = lmfixture.Item("count", 1);
            testCase.verifyError(@() item.validate(), "linkml:MissingRequired");
            item.id = "I:2";
            item.validate();  % should not error
        end

        function structRoundTrip(testCase)
            item = lmfixture.Item("id", "I:3", "tags", "x");
            s = item.toStruct();
            testCase.verifyEqual(s.id, "I:3");
            testCase.verifyFalse(isfield(s, 'count'));  % unset slots omitted
            back = linkml_runtime.Base.fromStruct('lmfixture.Item', s);
            testCase.verifyEqual(back.id, item.id);
            testCase.verifyEqual(back.tags, item.tags);
        end

        function jsonRoundTripNested(testCase)
            box = lmfixture.Box("id", "B:1", "label", "toys", "items", ...
                [lmfixture.Item("id", "I:1", "count", 1), ...
                 lmfixture.Item("id", "I:2", "count", 2)]);
            txt = box.toJson();
            back = linkml_runtime.Base.fromJson('lmfixture.Box', txt);
            testCase.verifyEqual(back.id, "B:1");
            testCase.verifyNumElements(back.items, 2);
            testCase.verifyEqual(back.items(2).count, int64(2));
        end

        function patternValidator(testCase)
            linkml_runtime.mustMatchPattern("ab@cd.ef", "\S+@\S+\.\S+");
            testCase.verifyError( ...
                @() linkml_runtime.mustMatchPattern("nope", "\S+@\S+\.\S+"), ...
                "linkml:PatternMismatch");
        end
    end
end
