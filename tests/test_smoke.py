"""Basic package import test."""

from importlib import import_module


def test_package_import():
    """Verify that the project package can be imported."""
    module = import_module("capital_budget_explorer")
    assert module.__name__ == "capital_budget_explorer"
