"""MATLAB class generator for LinkML schemas.

Generates a MATLAB namespace (package) folder ``+<namespace>/`` containing
(a dotted namespace such as ``nansen.metadata`` nests one folder per level):

* one ``classdef`` file per LinkML class (inheriting along ``is_a``),
* one enumeration classdef per LinkML enum (with the original permissible-
  value text preserved on a ``Text`` property),
* an embedded copy of the linkml-matlab runtime under
  ``+<namespace>/+runtime/`` so generated code has **no** external MATLAB
  dependencies,
* a ``generationInfo()`` provenance function.

Target: MATLAB R2021a or newer.
"""

from __future__ import annotations

import datetime
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from linkml.utils.generator import Generator
from linkml_runtime.linkml_model.meta import (
    ClassDefinition,
    EnumDefinition,
    SlotDefinition,
)
from linkml_runtime.utils.formatutils import camelcase, underscore

__version__ = "0.1.0"

THIS_DIR = Path(__file__).parent
TEMPLATE_DIR = THIS_DIR / "templates"
RUNTIME_DIR = THIS_DIR / "runtime" / "+linkml_runtime"

# Token used by the runtime source files; rewritten on embed.
RUNTIME_TOKEN = "linkml_runtime."

# Mapping from LinkML builtin type *bases* to MATLAB types.
# (Resolved via the type's `base` after walking `typeof` chains.)
BASE_TYPE_MAP = {
    "str": "string",
    "int": "int64",
    "float": "double",
    "Decimal": "double",
    "Bool": "logical",
    "XSDDate": "datetime",
    "XSDDateTime": "datetime",
    "XSDTime": "datetime",
    "URI": "string",
    "URIorCURIE": "string",
    "Curie": "string",
    "NCName": "string",
    "NodeIdentifier": "string",
    "ElementIdentifier": "string",
}

MATLAB_KEYWORDS = {
    "arguments", "break", "case", "catch", "classdef", "continue", "else",
    "elseif", "end", "enumeration", "events", "for", "function", "global",
    "if", "methods", "otherwise", "parfor", "persistent", "properties",
    "return", "spmd", "switch", "try", "while",
}


def matlab_identifier(name: str) -> str:
    """Sanitize a name into a valid MATLAB identifier."""
    ident = re.sub(r"[^0-9A-Za-z_]", "_", name)
    ident = re.sub(r"_+", "_", ident).strip("_") or "x"
    if ident[0].isdigit():
        ident = "x" + ident
    if ident.lower() in MATLAB_KEYWORDS:
        ident += "_"
    return ident


def matlab_namespace(name: str) -> str:
    """Sanitize a dotted MATLAB namespace, e.g. ``nansen.metadata``.

    Each dot-separated segment is sanitized independently so that the dots,
    which separate MATLAB package levels, survive.
    """
    segments = [seg for seg in str(name).split(".") if seg.strip()]
    if not segments:
        segments = [name]
    return ".".join(matlab_identifier(seg).lower() for seg in segments)


def namespace_dir(root: Path, namespace: str) -> Path:
    """Map a dotted namespace onto its nested ``+pkg`` folder chain."""
    for segment in namespace.split("."):
        root = root / f"+{segment}"
    return root


def _wrap_comment(text: Optional[str], width: int = 66) -> List[str]:
    if not text:
        return []
    words = " ".join(str(text).split()).split(" ")
    lines: List[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _mstring(text: str) -> str:
    """Escape text for inclusion in a double-quoted MATLAB string."""
    return text.replace('"', '""')


@dataclass
class MatlabGenerator(Generator):
    """Generate MATLAB classdef files from a LinkML schema."""

    generatorname = os.path.basename(__file__)
    generatorversion = __version__
    valid_formats = ["matlab"]
    uses_schemaloader = False
    requires_metamodel = False

    namespace: Optional[str] = None
    class_style: str = "handle"  # "handle" | "value"

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.class_style not in ("handle", "value"):
            raise ValueError(
                f"class_style must be 'handle' or 'value', got {self.class_style!r}"
            )
        self.ns = matlab_namespace(
            self.namespace or underscore(self.schemaview.schema.name)
        )
        self._env = Environment(
            loader=FileSystemLoader(str(TEMPLATE_DIR)),
            undefined=StrictUndefined,
            trim_blocks=False,
            lstrip_blocks=False,
            keep_trailing_newline=True,
        )

    # ------------------------------------------------------------------ #
    # Naming
    # ------------------------------------------------------------------ #

    def class_name(self, linkml_name: str) -> str:
        return matlab_identifier(camelcase(linkml_name))

    def slot_name(self, slot: SlotDefinition) -> str:
        """MATLAB property name for a slot (PascalCase, per MATLAB conventions)."""
        # underscore() first so hyphenated/spaced slot names split into words
        # that camelcase() can capitalize.
        return matlab_identifier(camelcase(underscore(slot.alias or slot.name)))

    def slot_data_name(self, slot: SlotDefinition) -> str:
        """Struct/JSON field name for a slot: the sanitized LinkML slot name.

        Kept distinct from the PascalCase property name so that serialized
        data uses the schema's own slot names.
        """
        return matlab_identifier(underscore(slot.alias or slot.name))

    @property
    def runtime_ns(self) -> str:
        return f"{self.ns}.runtime"

    # ------------------------------------------------------------------ #
    # Type mapping
    # ------------------------------------------------------------------ #

    def _resolve_type(self, range_name: Optional[str]) -> Dict[str, Any]:
        """Map a slot range to a MATLAB type descriptor."""
        sv = self.schemaview
        if range_name is None:
            range_name = sv.schema.default_range or "string"
        if range_name in sv.all_classes():
            return {
                "mtype": f"{self.ns}.{self.class_name(range_name)}",
                "kind": "class",
            }
        if range_name in sv.all_enums():
            return {
                "mtype": f"{self.ns}.{self.class_name(range_name)}",
                "kind": "enum",
            }
        # Walk typeof chain until a builtin base is found.
        seen = set()
        current = range_name
        while current and current not in seen:
            seen.add(current)
            type_def = sv.all_types().get(current)
            if type_def is None:
                break
            if type_def.base and type_def.base in BASE_TYPE_MAP:
                return {"mtype": BASE_TYPE_MAP[type_def.base], "kind": "primitive"}
            current = type_def.typeof
        # Unknown: leave the property untyped.
        return {"mtype": None, "kind": "any"}

    # ------------------------------------------------------------------ #
    # Property declarations
    # ------------------------------------------------------------------ #

    def _property_decl(self, slot: SlotDefinition) -> Dict[str, Any]:
        name = self.slot_name(slot)
        tinfo = self._resolve_type(slot.range)
        mtype = tinfo["mtype"]

        validators: List[str] = []
        if not slot.multivalued:
            validators.append("mustBeScalarOrEmpty")
        if slot.pattern and mtype == "string":
            pattern = _mstring(str(slot.pattern))
            validators.append(
                f'{self.runtime_ns}.mustMatchPattern({name}, "{pattern}")'
            )
        if slot.minimum_value is not None and mtype in ("int64", "double"):
            validators.append(
                f"mustBeGreaterThanOrEqual({name}, {slot.minimum_value})"
            )
        if slot.maximum_value is not None and mtype in ("int64", "double"):
            validators.append(
                f"mustBeLessThanOrEqual({name}, {slot.maximum_value})"
            )

        if mtype is None:
            decl = name
            if validators and not slot.multivalued:
                decl += " {mustBeScalarOrEmpty}"
        else:
            decl = f"{name} (1, :) {mtype}"
            if validators:
                decl += " {" + ", ".join(validators) + "}"
            decl += f" = {mtype}.empty(1, 0)"

        comment_lines = _wrap_comment(slot.description)
        if slot.required or slot.identifier or slot.key:
            comment_lines.append("(required)")

        return {
            "name": name,
            "decl": decl,
            "comment_lines": comment_lines,
        }

    # ------------------------------------------------------------------ #
    # Rendering
    # ------------------------------------------------------------------ #

    def _render_class(self, cls: ClassDefinition) -> str:
        sv = self.schemaview
        name = self.class_name(cls.name)

        # Superclasses: is_a parent first, then mixins via MATLAB multiple
        # inheritance. Mixin slots are inherited, not flattened, so that a
        # class using a mixin is-a instance of the mixin type.
        supers: List[str] = []
        parent_slot_names = set()
        for parent in ([cls.is_a] if cls.is_a else []) + list(cls.mixins or []):
            supers.append(f"{self.ns}.{self.class_name(parent)}")
            parent_slot_names |= {
                s.name for s in sv.class_induced_slots(parent)
            }
        if not supers:
            supers = [f"{self.runtime_ns}.Base"]
        superclass = " & ".join(supers)

        induced = sv.class_induced_slots(cls.name)
        own_slots = [s for s in induced if s.name not in parent_slot_names]

        required_names = [
            self.slot_name(s)
            for s in induced
            if s.required or s.identifier or s.key
        ]
        if required_names:
            required_literal = "[" + " ".join(f'"{n}"' for n in required_names) + "]"
        else:
            required_literal = "string.empty(1, 0)"

        # Per-property slot metadata over *all* induced slots, so the runtime
        # can serialize with the schema's own slot names, emit multivalued
        # slots as JSON arrays, and treat non-inlined class ranges as
        # identifier references. Emitted as overridden static methods (MATLAB
        # forbids redefining a superclass Constant property), so each class
        # carries its full metadata.
        slot_info_lines = []
        for s in induced:
            tinfo = self._resolve_type(s.range)
            is_reference = tinfo["kind"] == "class" and not sv.is_inlined(s)
            slot_info_lines.append(
                f'map.{self.slot_name(s)} = struct('
                f'"slot", "{self.slot_data_name(s)}", '
                f'"multivalued", {"true" if s.multivalued else "false"}, '
                f'"reference", {"true" if is_reference else "false"});'
            )

        identifier_property = ""
        for s in induced:
            if s.identifier or s.key:
                identifier_property = self.slot_name(s)
                break

        template = self._env.get_template("classdef.m.jinja2")
        return template.render(
            name=name,
            linkml_name=cls.name,
            full_name=f"{self.ns}.{name}",
            # Mixins are abstract: they only exist to be inherited from.
            abstract=bool(cls.abstract or cls.mixin),
            superclass=superclass,
            description_lines=_wrap_comment(cls.description),
            properties=[self._property_decl(s) for s in own_slots],
            required_literal=required_literal,
            slot_info_lines=slot_info_lines,
            identifier_property=identifier_property,
            class_style=self.class_style,
            runtime_ns=self.runtime_ns,
            schema_name=sv.schema.name,
            generator_version=__version__,
        )

    def _render_enum(self, enum: EnumDefinition) -> str:
        name = self.class_name(enum.name)
        members = []
        used = set()
        for pv_name, pv in enum.permissible_values.items():
            ident = matlab_identifier(pv_name)
            while ident in used:
                ident += "_"
            used.add(ident)
            members.append({"identifier": ident, "text": _mstring(pv_name)})

        template = self._env.get_template("enum.m.jinja2")
        return template.render(
            name=name,
            linkml_name=enum.name,
            description_lines=_wrap_comment(enum.description),
            members=members,
            schema_name=self.schemaview.schema.name,
            generator_version=__version__,
        )

    def _render_generation_info(self) -> str:
        schema = self.schemaview.schema
        template = self._env.get_template("generationInfo.m.jinja2")
        return template.render(
            generator_version=__version__,
            schema_name=schema.name or "",
            schema_id=schema.id or "",
            schema_version=schema.version or "",
            class_style=self.class_style,
            generated_on=datetime.datetime.now().isoformat(timespec="seconds"),
        )

    # ------------------------------------------------------------------ #
    # Runtime embedding
    # ------------------------------------------------------------------ #

    def _embed_runtime(self, pkg_dir: Path) -> List[Path]:
        runtime_dir = pkg_dir / "+runtime"
        runtime_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for src in sorted(RUNTIME_DIR.glob("*.m")):
            text = src.read_text()
            text = text.replace(RUNTIME_TOKEN, f"{self.runtime_ns}.")
            if self.class_style == "value":
                # matlab.mixin.SetGet is a handle mixin, so value-style
                # output drops it and Base becomes a plain value class.
                text = text.replace(
                    "classdef Base < matlab.mixin.SetGet", "classdef Base"
                )
            dest = runtime_dir / src.name
            dest.write_text(text)
            written.append(dest)
        return written

    # ------------------------------------------------------------------ #
    # Entry point
    # ------------------------------------------------------------------ #

    def _check_value_style_references(self) -> None:
        """Reject value-style output for schemas with reference slots.

        Reference resolution wires multiple properties to the *same* object,
        which value semantics cannot express (every assignment copies).
        """
        sv = self.schemaview
        for cls in sv.all_classes().values():
            for s in sv.class_induced_slots(cls.name):
                if s.range in sv.all_classes() and not sv.is_inlined(s):
                    raise ValueError(
                        f"Slot '{s.name}' on class '{cls.name}' is a "
                        "non-inlined reference, which requires handle "
                        "semantics to resolve to shared objects. Use "
                        "class_style='handle', or mark the slot inlined."
                    )

    def serialize(self, directory: str = ".", **kwargs) -> str:
        sv = self.schemaview
        if self.class_style == "value":
            self._check_value_style_references()
        out_dir = Path(directory)
        pkg_dir = namespace_dir(out_dir, self.ns)
        pkg_dir.mkdir(parents=True, exist_ok=True)

        written: List[Path] = []

        for cls in sv.all_classes().values():
            path = pkg_dir / f"{self.class_name(cls.name)}.m"
            path.write_text(self._render_class(cls))
            written.append(path)

        for enum in sv.all_enums().values():
            path = pkg_dir / f"{self.class_name(enum.name)}.m"
            path.write_text(self._render_enum(enum))
            written.append(path)

        info_path = pkg_dir / "generationInfo.m"
        info_path.write_text(self._render_generation_info())
        written.append(info_path)

        written.extend(self._embed_runtime(pkg_dir))

        lines = [f"Generated {len(written)} files in {pkg_dir}:"]
        lines += [f"  {p.relative_to(out_dir)}" for p in written]
        return "\n".join(lines)
