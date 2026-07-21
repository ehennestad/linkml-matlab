# linkml-matlab

Generate MATLAB classes (`classdef`) from [LinkML](https://linkml.io) schemas.

The generator is written in Python (like all LinkML generators) and emits
self-contained MATLAB code: a namespace folder `+<namespace>/` with one
classdef per LinkML class, enumeration classes for LinkML enums, and an
**embedded runtime** (`+<namespace>/+runtime/`) providing construction,
validation, and JSON (de)serialization. Generated code has **no external
MATLAB dependencies** — users just drop the folder on their path.

Target: MATLAB R2021a or newer.

## Installation

```bash
pip install linkml-matlab        # once published; for now:
pip install -e .
```

## Usage

```bash
gen-matlab my_schema.yaml -d output/ --namespace myschema --class-style handle
```

Options:

| Option | Default | Description |
| ------ | ------- | ----------- |
| `-d, --output-dir` | `.` | Directory in which `+<namespace>/` is created |
| `-n, --namespace` | schema name | MATLAB namespace (package) name |
| `--class-style` | `handle` | `handle` (reference semantics) or `value` |

Or from Python:

```python
from linkml_matlab import MatlabGenerator

gen = MatlabGenerator("my_schema.yaml", class_style="handle")
print(gen.serialize(directory="output"))
```

## Generated code, in MATLAB

```matlab
addpath("output")   % folder containing +personinfo

p = personinfo.Person( ...
    "id", "P:001", ...
    "name", "Alma", ...
    "age", 41, ...
    "status", personinfo.PersonStatus.ALIVE, ...
    "pets", personinfo.Pet("id", "PT:1", "name", "Nusse", "species", "cat"));

p.validate()          % errors if a required slot is unset
txt = p.toJson();     % JSON serialization
q = personinfo.Person.fromJson(txt);   % round-trip
```

## Mapping

| LinkML | MATLAB |
| ------ | ------ |
| class | `classdef` in `+<namespace>/`, inheriting along `is_a` (mixin slots are flattened in) |
| abstract class | `classdef (Abstract)` |
| enum | enumeration classdef; original permissible-value text preserved on a `Text` property |
| slot | property; scalar slots are `{mustBeScalarOrEmpty}` so *unset* is representable as empty |
| `multivalued` | `(1, :)` array property |
| `required` / `identifier` / `key` | listed in `RequiredProperties`, checked by `validate()` |
| `pattern` | property validator (`runtime.mustMatchPattern`) |
| `minimum_value` / `maximum_value` | `mustBeGreaterThanOrEqual` / `mustBeLessThanOrEqual` |
| `string`, `uri`, `curie`, ... | `string` |
| `integer` | `int64` |
| `float`, `double`, `decimal` | `double` |
| `boolean` | `logical` |
| `date`, `datetime`, `time` | `datetime` |

Each generated package also contains a `generationInfo()` function stamping
the generator version, schema name/id/version, class style, and generation
time — since embedded output has no package-manager metadata to record what
produced it.

## Why an embedded runtime?

The LinkML ecosystem convention for generated code is a shared runtime
library (like `linkml-runtime` for Python). MATLAB dependency management is
thin enough that requiring users to install a separate toolbox first is real
friction, so linkml-matlab instead **copies** the runtime into each generated
package, namespaced under `+<namespace>/+runtime/` so multiple generated
packages (possibly produced by different generator versions) can coexist on
one path without shadowing each other.

The runtime sources live in `src/linkml_matlab/runtime/+linkml_runtime/` as
plain, testable MATLAB files. At generation time the `linkml_runtime.` prefix
is rewritten to `<namespace>.runtime.`, and for `--class-style value` the
`< handle` superclass is dropped from `Base`.

## Development

```bash
pip install -e ".[dev]"
pytest
```

MATLAB-side tests for the runtime live in `tests/matlab/` and are run in
MATLAB (they are not part of the Python test suite):

```matlab
cd tests/matlab
results = runtests;
```

## Known limitations (early scaffold)

- Multivalued object slots are treated as arrays; `inlined` dict form
  (`inlined_as_list: false`) is not yet given dictionary semantics.
- `time` maps to `datetime`, not `duration`.
- No YAML I/O on the MATLAB side yet (JSON only).
- Slot-level `any_of` / `exactly_one_of` ranges are not resolved.

## License

MIT
