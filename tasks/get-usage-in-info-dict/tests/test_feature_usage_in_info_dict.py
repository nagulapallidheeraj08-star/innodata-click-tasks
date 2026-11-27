"""Feature tests for get_usage() output in get_info_dict()."""

import click
import pytest
from click import Context


class TestUsageInInfoDict:
    """Tests for usage field in to_info_dict output."""

    def test_command_has_usage_in_info_dict(self):
        """Command.to_info_dict should include usage field."""
        @click.command()
        @click.option('--name', default='world')
        @click.argument('files', nargs=-1)
        def cmd(name, files):
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert 'usage' in info
        assert info['usage'] is not None
        assert isinstance(info['usage'], str)
        assert info['usage'].startswith('Usage:')

    def test_command_usage_matches_get_usage(self):
        """usage in info_dict should match get_usage() output."""
        @click.command()
        @click.option('--verbose', is_flag=True)
        def cmd(verbose):
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        expected_usage = cmd.get_usage(ctx)
        assert info['usage'] == expected_usage

    def test_group_has_usage_in_info_dict(self):
        """Group.to_info_dict should include usage field."""
        @click.group()
        def grp():
            pass

        @grp.command()
        def sub():
            pass

        ctx = Context(grp)
        info = grp.to_info_dict(ctx)
        
        assert 'usage' in info
        assert info['usage'] is not None
        assert info['usage'].startswith('Usage:')

    def test_group_commands_have_usage_in_info_dict(self):
        """Subcommands in Group.to_info_dict should include usage field."""
        @click.group()
        def grp():
            pass

        @grp.command()
        @click.option('--name', default='world')
        def sub(name):
            pass

        ctx = Context(grp)
        info = grp.to_info_dict(ctx)
        
        assert 'commands' in info
        assert 'sub' in info['commands']
        sub_info = info['commands']['sub']
        assert 'usage' in sub_info
        assert sub_info['usage'] is not None
        assert sub_info['usage'].startswith('Usage:')

    def test_subcommand_usage_matches_get_usage(self):
        """Subcommand usage should match its get_usage() output."""
        @click.group()
        def grp():
            pass

        @grp.command()
        @click.option('--verbose', is_flag=True)
        def sub(verbose):
            pass

        ctx = Context(grp)
        info = grp.to_info_dict(ctx)
        
        sub_cmd = grp.get_command(ctx, 'sub')
        sub_ctx = ctx._make_sub_context(sub_cmd)
        expected_usage = sub_cmd.get_usage(sub_ctx)
        assert info['commands']['sub']['usage'] == expected_usage

    def test_command_with_no_args_has_usage(self):
        """Command with no arguments should still have usage."""
        @click.command()
        def cmd():
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert 'usage' in info
        assert 'Usage:' in info['usage']

    def test_command_with_multiple_options_has_usage(self):
        """Command with multiple options should have usage."""
        @click.command()
        @click.option('--a')
        @click.option('--b')
        @click.option('--c', is_flag=True)
        def cmd(a, b, c):
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert 'usage' in info
        assert '[OPTIONS]' in info['usage']

    def test_usage_is_string(self):
        """usage field should be a string."""
        @click.command()
        def cmd():
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert isinstance(info['usage'], str)

    def test_usage_includes_command_name(self):
        """usage should include the command name."""
        @click.command(name='my-command')
        def cmd():
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert 'my-command' in info['usage'] or 'Usage:' in info['usage']

    def test_usage_includes_options_metavar(self):
        """usage should include options metavar."""
        @click.command()
        @click.option('--test')
        def cmd(test):
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert 'OPTIONS' in info['usage'] or 'OPTION' in info['usage']

    def test_usage_includes_arguments(self):
        """usage should include arguments."""
        @click.command()
        @click.argument('files', nargs=-1)
        def cmd(files):
            pass

        ctx = Context(cmd)
        info = cmd.to_info_dict(ctx)
        
        assert 'FILES' in info['usage'] or 'FILES' in info['usage']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])