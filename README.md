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
| `-n, --namespace` | schema name | MATLAB namespace (package) name; dotted names (`nansen.metadata`) nest package folders |
| `--class-style` | `handle` | `handle` (reference semantics) or `value` |

Or from Python:

```python
from linkml_matlab import MatlabGenerator

gen = MatlabGenerator("my_schema.yaml", class_style="handle")
print(gen.serialize(directory="output"))
```

## Generated code, in MATLAB

Slot names become PascalCase properties, and constructors take validated
name-value arguments (an `arguments` block restricted to the class's own
properties):

```matlab
addpath("output")   % folder containing +personinfo

p = personinfo.Person( ...
    Id="P:001", ...
    Name="Alma", ...
    Age=41, ...
    Status=personinfo.PersonStatus.ALIVE, ...
    Pets=personinfo.Pet(Id="PT:1", Name="Nusse", Species="cat"));

p.validate()          % errors if a required slot is unset
txt = p.toJson();     % JSON serialization
q = personinfo.Person.fromJson(txt);   % round-trip
```

Serialized data always uses the schema's own slot names (`birth_date`, not
`BirthDate`), so JSON round-trips with other LinkML tooling. Multivalued
slots serialize as JSON arrays even when they hold a single element.

### References

A slot whose range is a class with an `identifier`, and which is not marked
`inlined`, is a LinkML *reference*: in MATLAB you assign real objects, but
the JSON carries only their identifiers. On load, the runtime decodes the
whole document, indexes every identified object, and resolves references to
the same handles as the inlined objects — rebuilding the object graph,
forward references included. Serializing a reference to an object with an
unset identifier raises `linkml:MissingIdentifier`; loading a dangling
identifier raises `linkml:UnresolvedReference`.

Because resolution wires multiple properties to the *same* object, reference
slots require `--class-style handle`; generation fails with a clear error for
`value` style.

## Mapping

| LinkML | MATLAB |
| ------ | ------ |
| class | `classdef` in `+<namespace>/`, inheriting along `is_a` |
| mixin | abstract classdef, combined via multiple inheritance (`classdef Person < ns.NamedThing & ns.HasAliases`), so `isa(p, 'ns.HasAliases')` holds |
| abstract class | `classdef (Abstract)` |
| enum | enumeration classdef; original permissible-value text preserved on a `Text` property |
| slot | PascalCase property; scalar slots are `{mustBeScalarOrEmpty}` so *unset* is representable as empty |
| `multivalued` | `(1, :)` array property; always a JSON array in serialized form |
| non-inlined class range | object-typed property, serialized as identifier reference (see above) |
| `required` / `identifier` / `key` | listed by `requiredProperties()`, checked by `validate()` |
| `pattern` | property validator (`runtime.mustMatchPattern`) |
| `minimum_value` / `maximum_value` | `mustBeGreaterThanOrEqual` / `mustBeLessThanOrEqual` |
| `string`, `uri`, `curie`, ... | `string` |
| `integer` | `int64` |
| `float`, `double`, `decimal` | `double` |
| `boolean` | `logical` |
| `date`, `datetime`, `time` | `datetime` |

Each class also carries hidden static metadata methods — `slotInfo()`
(property-to-slot names, multivaluedness, reference-ness),
`identifierProperty()`, and `requiredProperties()` — which the runtime uses
for (de)serialization and validation. They are emitted per class because
MATLAB does not allow a subclass to redefine a superclass `Constant`
property, while static methods can be overridden along an `is_a` chain.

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
is rewritten to `<namespace>.runtime.`. `Base` inherits `matlab.mixin.SetGet`
(handle semantics plus `set`/`get` methods); for `--class-style value` that
superclass is dropped and generated constructors assign properties directly.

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

## Known limitations

- `inlined_as_dict` is not supported; inlined multivalued slots read and
  write list form only. (MATLAB's `jsondecode` rewrites non-identifier JSON
  keys such as `"P:1"`, which would corrupt dict-form identifiers.)
- Deserializing a slot whose declared range is an abstract class or mixin
  fails at instantiation; type-designator (`@type`) support would be needed
  to pick the concrete class.
- Slot-level `any_of` / `exactly_one_of` ranges are not resolved.
- `time` maps to `datetime`, not `duration`.
- No YAML I/O on the MATLAB side (JSON only).

## License

MIT
