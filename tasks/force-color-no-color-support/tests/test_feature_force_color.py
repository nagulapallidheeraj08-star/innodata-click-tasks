"""Feature tests for FORCE_COLOR and NO_COLOR environment variable support."""

import os
import sys
from io import StringIO

import click
import pytest


class TestForceColorNoColor:
    """Tests for FORCE_COLOR and NO_COLOR environment variable support."""

    def setup_method(self):
        """Save original environment."""
        self.old_force_color = os.environ.get("FORCE_COLOR")
        self.old_no_color = os.environ.get("NO_COLOR")
        # Clear both
        if "FORCE_COLOR" in os.environ:
            del os.environ["FORCE_COLOR"]
        if "NO_COLOR" in os.environ:
            del os.environ["NO_COLOR"]

    def teardown_method(self):
        """Restore original environment."""
        if self.old_force_color is not None:
            os.environ["FORCE_COLOR"] = self.old_force_color
        elif "FORCE_COLOR" in os.environ:
            del os.environ["FORCE_COLOR"]
        if self.old_no_color is not None:
            os.environ["NO_COLOR"] = self.old_no_color
        elif "NO_COLOR" in os.environ:
            del os.environ["NO_COLOR"]

    def test_no_color_disables_color(self):
        """NO_COLOR=1 should disable color output."""
        os.environ["NO_COLOR"] = "1"
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes, got {repr(result)}"
        assert result == "hello\n"

    def test_no_color_empty_value_disables_color(self):
        """NO_COLOR= (empty) should disable color output."""
        os.environ["NO_COLOR"] = ""
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes, got {repr(result)}"

    def test_force_color_enables_color(self):
        """FORCE_COLOR=1 should enable color output even in non-TTY."""
        os.environ["FORCE_COLOR"] = "1"
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" in result, f"Expected ANSI codes, got {repr(result)}"

    def test_force_color_true_enables_color(self):
        """FORCE_COLOR=true should enable color output."""
        os.environ["FORCE_COLOR"] = "true"
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" in result, f"Expected ANSI codes, got {repr(result)}"

    def test_force_color_non_zero_enables_color(self):
        """FORCE_COLOR=2 should enable color output (any non-zero, non-empty)."""
        os.environ["FORCE_COLOR"] = "2"
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" in result, f"Expected ANSI codes, got {repr(result)}"

    def test_force_color_zero_disables_color(self):
        """FORCE_COLOR=0 should disable color output."""
        os.environ["FORCE_COLOR"] = "0"
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes, got {repr(result)}"

    def test_no_color_precedence_over_force_color(self):
        """NO_COLOR should take precedence over FORCE_COLOR."""
        os.environ["FORCE_COLOR"] = "1"
        os.environ["NO_COLOR"] = "1"
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes, got {repr(result)}"

    def test_no_color_empty_precedence_over_force_color(self):
        """NO_COLOR= (empty) should take precedence over FORCE_COLOR."""
        os.environ["FORCE_COLOR"] = "1"
        os.environ["NO_COLOR"] = ""
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes, got {repr(result)}"

    def test_auto_detect_no_tty_strips_color(self):
        """Without env vars, non-TTY should strip color (auto-detect)."""
        # Ensure no env vars
        if "FORCE_COLOR" in os.environ:
            del os.environ["FORCE_COLOR"]
        if "NO_COLOR" in os.environ:
            del os.environ["NO_COLOR"]
        output = StringIO()
        click.secho("hello", fg="red", file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes in non-TTY, got {repr(result)}"

    def test_explicit_color_overrides_env(self):
        """Explicit color=True/False should override environment variables."""
        os.environ["NO_COLOR"] = "1"
        output = StringIO()
        click.secho("hello", fg="red", color=True, file=output)
        result = output.getvalue()
        assert "\033[" in result, f"Expected ANSI codes with explicit color=True, got {repr(result)}"

        os.environ["FORCE_COLOR"] = "1"
        output = StringIO()
        click.secho("hello", fg="red", color=False, file=output)
        result = output.getvalue()
        assert "\033[" not in result, f"Expected no ANSI codes with explicit color=False, got {repr(result)}"

    def test_echo_respects_env_vars(self):
        """click.echo should respect FORCE_COLOR/NO_COLOR."""
        os.environ["FORCE_COLOR"] = "1"
        output = StringIO()
        click.echo(click.style("hello", fg="red"), file=output)
        result = output.getvalue()
        assert "\033[" in result

        os.environ["NO_COLOR"] = "1"
        del os.environ["FORCE_COLOR"]
        output = StringIO()
        click.echo(click.style("hello", fg="red"), file=output)
        result = output.getvalue()
        assert "\033[" not in result

    def test_style_always_generates_codes(self):
        """click.style should always generate ANSI codes (not affected by env)."""
        # style() generates codes regardless of env vars
        # The stripping happens in echo/secho
        os.environ["NO_COLOR"] = "1"
        result = click.style("hello", fg="red")
        assert "\033[" in result, "style() should always generate ANSI codes"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])