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
        function constructWithNameValueArguments(testCase)
            item = lmfixture.Item(Id="I:1", Count=3, Tags=["a" "b"]);
            testCase.verifyEqual(item.Id, "I:1");
            testCase.verifyEqual(item.Count, int64(3));
            testCase.verifyEqual(item.Tags, ["a" "b"]);
        end

        function unknownArgumentErrors(testCase)
            % The constructor arguments block only accepts class properties.
            testCase.verifyError( ...
                @() lmfixture.Item(Bogus=1), ?MException);
        end

        function validateRequired(testCase)
            item = lmfixture.Item(Count=1);
            testCase.verifyError(@() item.validate(), "linkml:MissingRequired");
            item.Id = "I:2";
            item.validate();  % should not error
        end

        function structRoundTrip(testCase)
            item = lmfixture.Item(Id="I:3", Tags="x");
            s = item.toStruct();
            % Struct fields use the LinkML slot names, not property names.
            testCase.verifyEqual(s.id, "I:3");
            testCase.verifyFalse(isfield(s, 'count'));  % unset slots omitted
            testCase.verifyFalse(isfield(s, 'Id'));
            back = linkml_runtime.Base.fromStruct('lmfixture.Item', s);
            testCase.verifyEqual(back.Id, item.Id);
            testCase.verifyEqual(back.Tags, item.Tags);
        end

        function fromStructAcceptsPropertyNames(testCase)
            s = struct("Id", "I:4", "Count", 2);
            item = linkml_runtime.Base.fromStruct('lmfixture.Item', s);
            testCase.verifyEqual(item.Id, "I:4");
            testCase.verifyEqual(item.Count, int64(2));
        end

        function jsonRoundTripNested(testCase)
            box = lmfixture.Box(Id="B:1", Label="toys", Items=...
                [lmfixture.Item(Id="I:1", Count=1), ...
                 lmfixture.Item(Id="I:2", Count=2)]);
            txt = box.toJson();
            back = linkml_runtime.Base.fromJson('lmfixture.Box', txt);
            testCase.verifyEqual(back.Id, "B:1");
            testCase.verifyNumElements(back.Items, 2);
            testCase.verifyEqual(back.Items(2).Count, int64(2));
        end

        function patternValidator(testCase)
            linkml_runtime.mustMatchPattern("ab@cd.ef", "\S+@\S+\.\S+");
            testCase.verifyError( ...
                @() linkml_runtime.mustMatchPattern("nope", "\S+@\S+\.\S+"), ...
                "linkml:PatternMismatch");
        end
    end
end
