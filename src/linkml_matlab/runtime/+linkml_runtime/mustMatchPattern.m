function mustMatchPattern(value, pattern)
%MUSTMATCHPATTERN Property validator for LinkML `pattern` constraints.
%   Errors unless every element of VALUE fully matches the regular
%   expression PATTERN. Empty values pass (required-ness is validated
%   separately via validate()).
%
%   This file is part of the embedded linkml-matlab runtime.

    if isempty(value)
        return
    end
    v = string(value);
    anchored = "^(?:" + pattern + ")$";
    for k = 1:numel(v)
        if isempty(regexp(v(k), anchored, 'once'))
            error("linkml:PatternMismatch", ...
                "Value ""%s"" does not match pattern ""%s"".", ...
                v(k), pattern);
        end
    end
end
