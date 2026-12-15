"""Fixtures for tests that run inside Home Assistant."""

from pathlib import Path

import pytest

import custom_components

# The test harness has its own custom_components folder: add this repository's.
REPOSITORY = str(Path(__file__).parents[2] / "custom_components")
if REPOSITORY not in custom_components.__path__:
    custom_components.__path__ = [*custom_components.__path__, REPOSITORY]


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from this repository."""
