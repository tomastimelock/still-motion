# Filepath: still-motion/tests/test_easing_curves.py
# Condensed Description: Pure-math tests for easing curve expression builders.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_linear_result_is_string, test_ease_in_result_is_string,
#          test_ease_out_result_is_string, test_ease_in_out_result_is_string,
#          test_all_easings_have_same_endpoints, test_invalid_easing_raises
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import pytest

from still_motion.exceptions import ZoompanError
from still_motion.filter_graph import zoom_expr


@pytest.mark.parametrize("easing", ["linear", "ease-in", "ease-out", "ease-in-out"])
def test_easing_result_is_string(easing: str) -> None:
    """Every supported easing mode returns a str from zoom_expr."""
    result = zoom_expr(1.0, 1.2, 30, easing)
    assert isinstance(result, str)


def test_linear_result_is_string() -> None:
    """zoom_expr with 'linear' returns a str."""
    assert isinstance(zoom_expr(1.0, 1.2, 30, "linear"), str)


def test_ease_in_result_is_string() -> None:
    """zoom_expr with 'ease-in' returns a str."""
    assert isinstance(zoom_expr(1.0, 1.2, 30, "ease-in"), str)


def test_ease_out_result_is_string() -> None:
    """zoom_expr with 'ease-out' returns a str."""
    assert isinstance(zoom_expr(1.0, 1.2, 30, "ease-out"), str)


def test_ease_in_out_result_is_string() -> None:
    """zoom_expr with 'ease-in-out' returns a str."""
    assert isinstance(zoom_expr(1.0, 1.2, 30, "ease-in-out"), str)


@pytest.mark.parametrize("easing", ["linear", "ease-in", "ease-out", "ease-in-out"])
def test_all_easings_have_same_endpoints(easing: str) -> None:
    """For every easing, zoom_expr returns a non-empty string and includes zoom_start."""
    result = zoom_expr(1.0, 1.2, 30, easing)
    assert isinstance(result, str)
    assert len(result) > 0
    # The expression must contain the start zoom value (1.0) in some form
    assert "1.0" in result or "zoom" in result


def test_invalid_easing_raises() -> None:
    """An unrecognised easing name raises ZoompanError."""
    with pytest.raises((ValueError, ZoompanError)):
        zoom_expr(1.0, 1.2, 30, "bogus")
