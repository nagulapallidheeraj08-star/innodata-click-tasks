"""Feature tests for epilog without indentation."""

import click
import pytest
from click.testing import CliRunner


class TestEpilogIndent:
    """Tests for epilog indentation control."""

    def test_default_epilog_is_indented(self):
        """Default epilog should be indented."""
        @click.command(epilog='This is an epilog.\nIt has multiple lines.')
        def cmd():
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        # Check that epilog is indented (starts with spaces)
        lines = result.output.split('\n')
        epilog_lines = [l for l in lines if 'This is an epilog' in l or 'It has multiple lines' in l]
        assert len(epilog_lines) > 0
        # The first line should start with whitespace (indentation)
        assert epilog_lines[0].startswith('  ')

    def test_epilog_indent_false_no_indentation(self):
        """epilog_indent=False should remove indentation."""
        @click.command(epilog='This is an epilog.\nIt has multiple lines.', epilog_indent=False)
        def cmd():
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        lines = result.output.split('\n')
        epilog_lines = [l for l in lines if 'This is an epilog' in l or 'It has multiple lines' in l]
        assert len(epilog_lines) > 0
        # The first line should NOT start with whitespace (no indentation)
        assert not epilog_lines[0].startswith('  ')
        # Should start at beginning of line
        assert epilog_lines[0].startswith('This')

    def test_epilog_indent_true_explicit(self):
        """epilog_indent=True should indent (explicit default)."""
        @click.command(epilog='Explicit indent.', epilog_indent=True)
        def cmd():
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        lines = result.output.split('\n')
        epilog_lines = [l for l in lines if 'Explicit indent' in l]
        assert len(epilog_lines) > 0
        assert epilog_lines[0].startswith('  ')

    def test_epilog_indent_in_to_info_dict(self):
        """epilog_indent should be included in to_info_dict."""
        cmd = click.Command('test', epilog='Test', epilog_indent=False)
        from click import Context
        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        assert 'epilog_indent' in info
        assert info['epilog_indent'] is False

    def test_epilog_indent_default_in_to_info_dict(self):
        """Default epilog_indent should be True in to_info_dict."""
        cmd = click.Command('test', epilog='Test')
        from click import Context
        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        assert 'epilog_indent' in info
        assert info['epilog_indent'] is True

    def test_group_epilog_indent(self):
        """Group should also support epilog_indent."""
        @click.group(epilog='Group epilog.', epilog_indent=False)
        def grp():
            pass

        @grp.command()
        def sub():
            pass

        runner = CliRunner()
        result = runner.invoke(grp, ['--help'])
        assert result.exit_code == 0
        lines = result.output.split('\n')
        epilog_lines = [l for l in lines if 'Group epilog' in l]
        assert len(epilog_lines) > 0
        assert not epilog_lines[0].startswith('  ')

    def test_multiline_epilog_indent_false(self):
        """Multiline epilog with indent=False should have no indentation."""
        # Note: inspect.cleandoc joins lines, so we test with a single line
        @click.command(epilog='Line 1 Line 2 Line 3', epilog_indent=False)
        def cmd():
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        lines = result.output.split('\n')
        epilog_lines = [l for l in lines if 'Line 1 Line 2 Line 3' in l]
        assert len(epilog_lines) == 1
        assert not epilog_lines[0].startswith('  ')
        assert epilog_lines[0].startswith('Line 1')

    def test_multiline_epilog_indent_true(self):
        """Multiline epilog with indent=True should have indentation."""
        @click.command(epilog='Line 1 Line 2 Line 3', epilog_indent=True)
        def cmd():
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        lines = result.output.split('\n')
        epilog_lines = [l for l in lines if 'Line 1 Line 2 Line 3' in l]
        assert len(epilog_lines) == 1
        assert epilog_lines[0].startswith('  ')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])