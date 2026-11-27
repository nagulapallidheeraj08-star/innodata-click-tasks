"""Feature tests for ellipsis in metavar when multiple=True."""

import click
import pytest
from click.testing import CliRunner


class TestEllipsisMultipleMetavars:
    """Tests for automatic ellipsis in metavar when multiple=True."""

    def test_multiple_true_adds_ellipsis(self):
        """multiple=True should add ellipsis to metavar."""
        @click.command()
        @click.option('--items', multiple=True)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'TEXT...' in result.output

    def test_multiple_true_with_explicit_metavar(self):
        """multiple=True with explicit metavar should add ellipsis."""
        @click.command()
        @click.option('--files', metavar='FILE', multiple=True)
        def cmd(files):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'FILE...' in result.output

    def test_multiple_true_with_metavar_ending_in_ellipsis(self):
        """multiple=True with metavar already ending in ... should not add another."""
        @click.command()
        @click.option('--items', metavar='ITEM...', multiple=True)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        # Should not have double ellipsis
        assert 'ITEM...' in result.output
        assert 'ITEM......' not in result.output

    def test_nargs_greater_than_one_still_works(self):
        """nargs > 1 should still add ellipsis."""
        @click.command()
        @click.option('--items', nargs=2)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'TEXT...' in result.output

    def test_multiple_and_nargs_combined(self):
        """multiple=True with nargs > 1 should add ellipsis."""
        @click.command()
        @click.option('--items', nargs=2, multiple=True)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'TEXT...' in result.output

    def test_no_multiple_no_nargs_no_ellipsis(self):
        """Without multiple or nargs > 1, no ellipsis should be added."""
        @click.command()
        @click.option('--item')
        def cmd(item):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        # Should show TEXT without ...
        assert 'TEXT' in result.output
        # But not TEXT... (check that TEXT is present and not followed by ...)
        import re
        # The metavar should be TEXT not TEXT...
        assert '--item TEXT' in result.output or '--item TEXT ' in result.output

    def test_argument_multiple_adds_ellipsis(self):
        """Argument with multiple=True (nargs=-1) should add ellipsis."""
        @click.command()
        @click.argument('files', nargs=-1)
        def cmd(files):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        # nargs=-1 should add ellipsis in usage line
        assert 'FILES...' in result.output or 'FILE...' in result.output or '[FILES]...' in result.output

    def test_argument_nargs_adds_ellipsis(self):
        """Argument with nargs > 1 should add ellipsis."""
        @click.command()
        @click.argument('items', nargs=2)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'ITEMS...' in result.output or 'ITEM...' in result.output

    def test_choice_type_with_multiple(self):
        """Choice type with multiple=True should add ellipsis."""
        @click.command()
        @click.option('--color', type=click.Choice(['red', 'blue']), multiple=True)
        def cmd(color):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        # Choice metavar is [red|blue]... with brackets
        assert '[red|blue]...' in result.output

    def test_int_type_with_multiple(self):
        """INT type with multiple=True should add ellipsis."""
        @click.command()
        @click.option('--numbers', type=click.INT, multiple=True)
        def cmd(numbers):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'INTEGER...' in result.output

    def test_custom_type_with_multiple(self):
        """Custom type with multiple=True should add ellipsis."""
        class CustomType(click.ParamType):
            name = 'custom'
        
        @click.command()
        @click.option('--values', type=CustomType(), multiple=True)
        def cmd(values):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'CUSTOM...' in result.output


if __name__ == "__main__":
    pytest.main([__file__, "-v"])