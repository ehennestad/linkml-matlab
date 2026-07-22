"""End-to-end tests for the MATLAB generator."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from linkml_matlab.cli import cli
from linkml_matlab.generator import (
    MatlabGenerator,
    matlab_identifier,
    matlab_namespace,
)

SCHEMA = str(Path(__file__).parent / "data" / "personinfo.yaml")


@pytest.fixture(scope="module")
def handle_output(tmp_path_factory):
    out = tmp_path_factory.mktemp("handle")
    MatlabGenerator(SCHEMA).serialize(directory=str(out))
    return out / "+personinfo"


@pytest.fixture(scope="module")
def value_output(tmp_path_factory):
    out = tmp_path_factory.mktemp("value")
    MatlabGenerator(SCHEMA, class_style="value").serialize(directory=str(out))
    return out / "+personinfo"


def test_expected_files(handle_output):
    for rel in [
        "NamedThing.m",
        "Person.m",
        "Pet.m",
        "Address.m",
        "PersonStatus.m",
        "generationInfo.m",
        "+runtime/Base.m",
        "+runtime/mustMatchPattern.m",
    ]:
        assert (handle_output / rel).is_file(), f"missing {rel}"


def test_inheritance(handle_output):
    person = (handle_output / "Person.m").read_text()
    named_thing = (handle_output / "NamedThing.m").read_text()
    assert "classdef Person < personinfo.NamedThing" in person
    assert "classdef (Abstract) NamedThing < personinfo.runtime.Base" in named_thing


def test_inherited_slots_not_redeclared(handle_output):
    person = (handle_output / "Person.m").read_text()
    # Id/Name live on NamedThing, not on Person.
    assert "Id (1, :) string" not in person
    assert "Age (1, :) int64" in person


def test_required_properties(handle_output):
    person = (handle_output / "Person.m").read_text()
    assert "function names = requiredProperties()" in person
    assert 'names = ["Id" "Name"];' in person
    address = (handle_output / "Address.m").read_text()
    assert "names = string.empty(1, 0);" in address


def test_property_types_and_validators(handle_output):
    person = (handle_output / "Person.m").read_text()
    assert "BirthDate (1, :) datetime {mustBeScalarOrEmpty}" in person
    assert "Pets (1, :) personinfo.Pet = personinfo.Pet.empty(1, 0)" in person
    assert (
        "CurrentAddress (1, :) personinfo.Address {mustBeScalarOrEmpty}" in person
    )
    assert "mustBeGreaterThanOrEqual(Age, 0)" in person
    assert "mustBeLessThanOrEqual(Age, 200)" in person
    assert 'personinfo.runtime.mustMatchPattern(Email, "\\S+@\\S+\\.\\S+")' in person


def test_constructor_arguments_block(handle_output):
    person = (handle_output / "Person.m").read_text()
    assert "function obj = Person(propValues)" in person
    assert "propValues.?personinfo.Person" in person
    assert "obj = obj@personinfo.NamedThing();" in person
    assert "obj.set(propValues);" in person


def test_value_style_constructor_assigns_in_loop(value_output):
    # set() comes from matlab.mixin.SetGet (a handle mixin), so value-style
    # classes assign properties directly instead.
    person = (value_output / "Person.m").read_text()
    assert "obj.set(propValues);" not in person
    assert "obj.(propName) = propValues.(propName);" in person


def test_slot_name_map(handle_output):
    person = (handle_output / "Person.m").read_text()
    # Own slots are remapped to PascalCase...
    assert '"BirthDate", "birth_date"' in person
    assert '"CurrentAddress", "current_address"' in person
    # ...and inherited slots appear too, since Constant properties shadow
    # rather than merge along the hierarchy.
    assert '"Id", "id"' in person
    address = (handle_output / "Address.m").read_text()
    assert '"Street", "street"' in address


def test_enum_members(handle_output):
    enum = (handle_output / "PersonStatus.m").read_text()
    assert 'ALIVE ("ALIVE")' in enum
    assert 'DEAD ("DEAD")' in enum
    # "not known" sanitized to a valid identifier, original text preserved.
    assert 'not_known ("not known")' in enum
    assert "Text (1, 1) string" in enum


def test_runtime_embedded_and_rewritten(handle_output):
    base = (handle_output / "+runtime" / "Base.m").read_text()
    assert "classdef Base < matlab.mixin.SetGet" in base
    assert "personinfo.runtime.Base" in base
    assert "linkml_runtime." not in base


def test_value_style(value_output):
    base = (value_output / "+runtime" / "Base.m").read_text()
    assert "classdef Base < matlab.mixin.SetGet" not in base
    assert "classdef Base" in base


def test_generation_info(handle_output):
    info = (handle_output / "generationInfo.m").read_text()
    assert '"personinfo"' in info
    assert '"handle"' in info


def test_static_constructors(handle_output):
    person = (handle_output / "Person.m").read_text()
    assert 'personinfo.runtime.Base.fromStruct("personinfo.Person", s)' in person
    assert 'personinfo.runtime.Base.fromJson("personinfo.Person", txt)' in person


def test_cli(tmp_path):
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [SCHEMA, "-d", str(tmp_path), "-n", "pinfo", "--class-style", "value"],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "+pinfo" / "Person.m").is_file()
    base = (tmp_path / "+pinfo" / "+runtime" / "Base.m").read_text()
    assert "pinfo.runtime." in base
    assert "< handle" not in base


def test_dotted_namespace_nests_package_folders(tmp_path):
    MatlabGenerator(SCHEMA, namespace="nansen.Metadata").serialize(
        directory=str(tmp_path)
    )
    pkg = tmp_path / "+nansen" / "+metadata"
    assert (pkg / "Person.m").is_file()
    assert (pkg / "+runtime" / "Base.m").is_file()
    person = (pkg / "Person.m").read_text()
    # Cross-references must be fully qualified from the path root, since
    # MATLAB does not resolve package names relative to an inner package.
    assert "classdef Person < nansen.metadata.NamedThing" in person
    assert "propValues.?nansen.metadata.Person" in person
    assert 'nansen.metadata.runtime.Base.fromJson("nansen.metadata.Person", txt)' in person


def test_matlab_namespace():
    assert matlab_namespace("nansen.metadata") == "nansen.metadata"
    assert matlab_namespace("My Pkg.Sub-Pkg") == "my_pkg.sub_pkg"
    assert matlab_namespace("personinfo") == "personinfo"


def test_matlab_identifier():
    assert matlab_identifier("not known") == "not_known"
    assert matlab_identifier("2nd-value") == "x2nd_value"
    assert matlab_identifier("end") == "end_"
