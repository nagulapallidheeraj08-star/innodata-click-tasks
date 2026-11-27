"""Feature tests for set and frozenset parameter types."""

import click
import pytest
from click.testing import CliRunner


class TestSetFrozensetParamTypes:
    """Tests for SET and FROZENSET parameter types."""

    def test_set_type_basic(self):
        """Basic SET type conversion from comma-separated string."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.SET)
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', 'a,b,c'])
        assert result.exit_code == 0
        assert isinstance(results['items'], set)
        assert results['items'] == {'a', 'b', 'c'}

    def test_frozenset_type_basic(self):
        """Basic FROZENSET type conversion from comma-separated string."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.FROZENSET)
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', 'x,y,z'])
        assert result.exit_code == 0
        assert isinstance(results['items'], frozenset)
        assert results['items'] == frozenset({'x', 'y', 'z'})

    def test_set_type_empty_string(self):
        """SET type with empty string returns empty set."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.SET)
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', ''])
        assert result.exit_code == 0
        assert results['items'] == set()

    def test_frozenset_type_empty_string(self):
        """FROZENSET type with empty string returns empty frozenset."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.FROZENSET)
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', ''])
        assert result.exit_code == 0
        assert results['items'] == frozenset()

    def test_set_type_with_whitespace(self):
        """SET type handles whitespace around items."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.SET)
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', 'a, b , c'])
        assert result.exit_code == 0
        assert results['items'] == {'a', 'b', 'c'}

    def test_set_type_with_int_item_type(self):
        """SET type with custom item type (int)."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.SetParamType(click.INT))
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', '1,2,3'])
        assert result.exit_code == 0
        assert isinstance(results['items'], set)
        assert results['items'] == {1, 2, 3}

    def test_frozenset_type_with_int_item_type(self):
        """FROZENSET type with custom item type (int)."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.FrozenSetParamType(click.INT))
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', '4,5,6'])
        assert result.exit_code == 0
        assert isinstance(results['items'], frozenset)
        assert results['items'] == frozenset({4, 5, 6})

    def test_set_type_default_inference(self):
        """SET type inferred from default=set()."""
        results = {}
        
        @click.command()
        @click.option('--items', default={'a', 'b'})
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        # Test default
        result = runner.invoke(cmd, [])
        assert result.exit_code == 0
        assert isinstance(results['items'], set)
        assert results['items'] == {'a', 'b'}

        # Test override
        results.clear()
        result = runner.invoke(cmd, ['--items', 'x,y'])
        assert result.exit_code == 0
        assert results['items'] == {'x', 'y'}

    def test_frozenset_type_default_inference(self):
        """FROZENSET type inferred from default=frozenset()."""
        results = {}
        
        @click.command()
        @click.option('--items', default=frozenset({'a', 'b'}))
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        # Test default
        result = runner.invoke(cmd, [])
        assert result.exit_code == 0
        assert isinstance(results['items'], frozenset)
        assert results['items'] == frozenset({'a', 'b'})

        # Test override
        results.clear()
        result = runner.invoke(cmd, ['--items', 'x,y'])
        assert result.exit_code == 0
        assert results['items'] == frozenset({'x', 'y'})

    def test_set_type_envvar(self):
        """SET type works with environment variables."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.SET, envvar='MY_ITEMS')
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        import os
        old_val = os.environ.get('MY_ITEMS')
        os.environ['MY_ITEMS'] = 'a,b,c'
        try:
            result = runner.invoke(cmd, [])
            assert result.exit_code == 0
            assert results['items'] == {'a', 'b', 'c'}
        finally:
            if old_val is not None:
                os.environ['MY_ITEMS'] = old_val
            else:
                os.environ.pop('MY_ITEMS', None)

    def test_frozenset_type_envvar(self):
        """FROZENSET type works with environment variables."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.FROZENSET, envvar='MY_ITEMS')
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        import os
        old_val = os.environ.get('MY_ITEMS')
        os.environ['MY_ITEMS'] = 'x,y,z'
        try:
            result = runner.invoke(cmd, [])
            assert result.exit_code == 0
            assert results['items'] == frozenset({'x', 'y', 'z'})
        finally:
            if old_val is not None:
                os.environ['MY_ITEMS'] = old_val
            else:
                os.environ.pop('MY_ITEMS', None)

    def test_set_type_multiple(self):
        """SET type with multiple=True accumulates values."""
        results = {}
        
        @click.command()
        @click.option('--item', type=click.SET, multiple=True)
        def cmd(item):
            results['item'] = item

        runner = CliRunner()
        result = runner.invoke(cmd, ['--item', 'a,b', '--item', 'c,d'])
        assert result.exit_code == 0
        # Each occurrence is converted to a set, then collected into a tuple
        assert isinstance(results['item'], tuple)
        assert len(results['item']) == 2

    def test_frozenset_type_multiple(self):
        """FROZENSET type with multiple=True accumulates values."""
        results = {}
        
        @click.command()
        @click.option('--item', type=click.FROZENSET, multiple=True)
        def cmd(item):
            results['item'] = item

        runner = CliRunner()
        result = runner.invoke(cmd, ['--item', 'a,b', '--item', 'c,d'])
        assert result.exit_code == 0
        assert isinstance(results['item'], tuple)
        assert len(results['item']) == 2

    def test_set_type_help_output(self):
        """SET type shows correct metavar in help."""
        @click.command()
        @click.option('--items', type=click.SET)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'SET' in result.output

    def test_frozenset_type_help_output(self):
        """FROZENSET type shows correct metavar in help."""
        @click.command()
        @click.option('--items', type=click.FROZENSET)
        def cmd(items):
            pass

        runner = CliRunner()
        result = runner.invoke(cmd, ['--help'])
        assert result.exit_code == 0
        assert 'FROZENSET' in result.output

    def test_set_type_invalid_input(self):
        """SET type rejects invalid input."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.SetParamType(click.INT))
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', 'a,b,c'])
        assert result.exit_code != 0
        assert 'invalid' in result.output.lower() or 'integer' in result.output.lower()

    def test_frozenset_type_invalid_input(self):
        """FROZENSET type rejects invalid input."""
        results = {}
        
        @click.command()
        @click.option('--items', type=click.FrozenSetParamType(click.INT))
        def cmd(items):
            results['items'] = items

        runner = CliRunner()
        result = runner.invoke(cmd, ['--items', 'a,b,c'])
        assert result.exit_code != 0
        assert 'invalid' in result.output.lower() or 'integer' in result.output.lower()

    def test_set_type_already_set(self):
        """SET type accepts already-converted set."""
        from click.types import SetParamType
        param_type = SetParamType()
        result = param_type({'a', 'b'}, None, None)
        assert result == {'a', 'b'}

    def test_frozenset_type_already_frozenset(self):
        """FROZENSET type accepts already-converted frozenset."""
        from click.types import FrozenSetParamType
        param_type = FrozenSetParamType()
        result = param_type(frozenset({'a', 'b'}), None, None)
        assert result == frozenset({'a', 'b'})

    def test_set_type_from_list(self):
        """SET type accepts list input."""
        from click.types import SetParamType
        param_type = SetParamType()
        result = param_type(['a', 'b', 'c'], None, None)
        assert result == {'a', 'b', 'c'}

    def test_frozenset_type_from_list(self):
        """FROZENSET type accepts list input."""
        from click.types import FrozenSetParamType
        param_type = FrozenSetParamType()
        result = param_type(['a', 'b', 'c'], None, None)
        assert result == frozenset({'a', 'b', 'c'})

    def test_set_type_from_tuple(self):
        """SET type accepts tuple input."""
        from click.types import SetParamType
        param_type = SetParamType()
        result = param_type(('a', 'b', 'c'), None, None)
        assert result == {'a', 'b', 'c'}

    def test_frozenset_type_from_tuple(self):
        """FROZENSET type accepts tuple input."""
        from click.types import FrozenSetParamType
        param_type = FrozenSetParamType()
        result = param_type(('a', 'b', 'c'), None, None)
        assert result == frozenset({'a', 'b', 'c'})

    def test_set_type_info_dict(self):
        """SET type to_info_dict works correctly."""
        from click.types import SetParamType, SET
        param_type = SetParamType(click.INT)
        info = param_type.to_info_dict()
        assert info['name'] == 'set'
        assert info['item_type']['name'] == 'integer'

        info = SET.to_info_dict()
        assert info['name'] == 'set'
        assert info['item_type']['name'] == 'text'

    def test_frozenset_type_info_dict(self):
        """FROZENSET type to_info_dict works correctly."""
        from click.types import FrozenSetParamType, FROZENSET
        param_type = FrozenSetParamType(click.INT)
        info = param_type.to_info_dict()
        assert info['name'] == 'frozenset'
        assert info['item_type']['name'] == 'integer'

        info = FROZENSET.to_info_dict()
        assert info['name'] == 'frozenset'
        assert info['item_type']['name'] == 'text'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])