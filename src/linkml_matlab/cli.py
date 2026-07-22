"""Command line interface for linkml-matlab (``gen-matlab``)."""

import click

from linkml_matlab.generator import MatlabGenerator, __version__


@click.command(name="gen-matlab")
@click.argument("yamlfile", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--output-dir",
    "-d",
    default=".",
    show_default=True,
    help="Directory in which the +<namespace> package folder chain is created.",
)
@click.option(
    "--namespace",
    "-n",
    default=None,
    help="MATLAB namespace (package) name. Dotted names such as "
    "'nansen.metadata' create nested package folders. Defaults to the "
    "schema name, sanitized and lowercased.",
)
@click.option(
    "--class-style",
    type=click.Choice(["handle", "value"]),
    default="handle",
    show_default=True,
    help="Whether generated classes use handle (reference) or value semantics.",
)
@click.option(
    "--mergeimports/--no-mergeimports",
    default=True,
    show_default=True,
    help="Merge imported schemas into the generated output.",
)
@click.version_option(__version__, "-V", "--version")
def cli(yamlfile, output_dir, namespace, class_style, mergeimports):
    """Generate MATLAB classdef files from a LinkML schema YAMLFILE."""
    generator = MatlabGenerator(
        yamlfile,
        namespace=namespace,
        class_style=class_style,
        mergeimports=mergeimports,
    )
    print(generator.serialize(directory=output_dir))


if __name__ == "__main__":
    cli()
