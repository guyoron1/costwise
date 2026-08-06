"""Click entrypoint for the Costwise CLI."""

from __future__ import annotations

import logging

import click

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(name)s: %(message)s")
logging.getLogger("costwise").setLevel(logging.INFO)


@click.group()
@click.version_option(package_name="costwise")
def cli() -> None:
    """Costwise — intelligent cost optimization for AI coding agents."""


from costwise.cli.doctor_cmd import doctor  # noqa: E402
from costwise.cli.gain_cmd import gain  # noqa: E402

cli.add_command(gain)
cli.add_command(doctor)

try:
    from costwise.cli.eval_cmd import eval_cmd  # noqa: E402
    cli.add_command(eval_cmd)
except ImportError:
    pass
