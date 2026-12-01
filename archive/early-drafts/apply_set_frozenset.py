#!/usr/bin/env python3
"""Apply set/frozenset implementation to Click source."""

# Read types.py
with open('src/click/types.py', 'r') as f:
    content = f.read()

# 1. Add SetInfoDict, SetParamType, FrozenSetParamType after Tuple class
tuple_end = content.find('def _guess_type(')
if tuple_end == -1:
    print('Could not find _guess_type')
    exit(1)

new_classes = '''

class SetInfoDict(ParamTypeInfoDict):
    item_type: ParamTypeInfoDict


class SetParamType(ParamType[set[t.Any]]):
    """A parameter type that converts a comma-separated string to a set.

    This type splits the input by commas and converts each item using the
    provided item type (default: string).

    :param item_type: the type to use for each item in the set. Defaults to
                      ``click.STRING``.

    .. versionadded:: 8.6
    """

    name = "set"
    envvar_list_splitter = ","

    def __init__(self, item_type: type[t.Any] | ParamType[t.Any] | None = None) -> None:
        self.item_type = convert_type(item_type) if item_type is not None else STRING

    def to_info_dict(self) -> SetInfoDict:
        return {
            "item_type": self.item_type.to_info_dict(),
            **super().to_info_dict(),
        }

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> set[t.Any]:
        if isinstance(value, set):
            return value
        if isinstance(value, str):
            if not value:
                return set()
            items = [item.strip() for item in value.split(",")]
            return {self.item_type(item, param, ctx) for item in items}
        if isinstance(value, (list, tuple)):
            return {self.item_type(item, param, ctx) for item in value}
        self.fail(f"Expected a comma-separated string, got {type(value).__name__}", param, ctx)


class FrozenSetParamType(ParamType[frozenset[t.Any]]):
    """A parameter type that converts a comma-separated string to a frozenset.

    This type splits the input by commas and converts each item using the
    provided item type (default: string).

    :param item_type: the type to use for each item in the frozenset. Defaults to
                      ``click.STRING``.

    .. versionadded:: 8.6
    """

    name = "frozenset"
    envvar_list_splitter = ","

    def __init__(self, item_type: type[t.Any] | ParamType[t.Any] | None = None) -> None:
        self.item_type = convert_type(item_type) if item_type is not None else STRING

    def to_info_dict(self) -> SetInfoDict:
        return {
            "item_type": self.item_type.to_info_dict(),
            **super().to_info_dict(),
        }

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> frozenset[t.Any]:
        if isinstance(value, frozenset):
            return value
        if isinstance(value, str):
            if not value:
                return frozenset()
            items = [item.strip() for item in value.split(",")]
            return frozenset(self.item_type(item, param, ctx) for item in items)
        if isinstance(value, (list, tuple)):
            return frozenset(self.item_type(item, param, ctx) for item in value)
        if isinstance(value, set):
            return frozenset(self.item_type(item, param, ctx) for item in value)
        self.fail(f"Expected a comma-separated string, got {type(value).__name__}", param, ctx)


'''

content = content[:tuple_end] + new_classes + content[tuple_end:]

# 2. Update _guess_type
content = content.replace(
    'if not isinstance(default, (tuple, list)):',
    'if not isinstance(default, (tuple, list, set, frozenset)):'
)

content = content.replace(
    '''    if not default:
        return None

    item = default[0]''',
    '''    if not default:
        return None

    # For set and frozenset, return the container type to enable
    # native SET/FROZENSET param type inference.
    if isinstance(default, set):
        return set
    if isinstance(default, frozenset):
        return frozenset

    item = next(iter(default))''')

# 3. Update convert_type
content = content.replace(
    '''    if guessed is bool:
        return BOOL

    if is_guessed:''',
    '''    if guessed is bool:
        return BOOL

    if guessed is set:
        return SET

    if guessed is frozenset:
        return FROZENSET

    if is_guessed:''')

# 4. Add SET and FROZENSET constants after UUID
content = content.replace(
    '''#: A UUID parameter.
UUID: t.Final[UUIDParameterType] = UUIDParameterType()


class OptionHelpExtra''',
    '''#: A UUID parameter.
UUID: t.Final[UUIDParameterType] = UUIDParameterType()

#: A set parameter type. Converts comma-separated strings to a set.
#: Can also be selected by using ``set`` as type or inferred from a
#: ``default=set()``.
#:
#: .. versionadded:: 8.6
SET: t.Final[SetParamType] = SetParamType()

#: A frozenset parameter type. Converts comma-separated strings to a frozenset.
#: Can also be selected by using ``frozenset`` as type or inferred from a
#: ``default=frozenset()``.
#:
#: .. versionadded:: 8.6
FROZENSET: t.Final[FrozenSetParamType] = FrozenSetParamType()


class OptionHelpExtra''')

with open('src/click/types.py', 'w') as f:
    f.write(content)

print('types.py updated')

# Update __init__.py
with open('src/click/__init__.py', 'r') as f:
    content = f.read()

content = content.replace(
    '''from .types import STRING as STRING
from .types import Tuple as Tuple
from .types import UNPROCESSED as UNPROCESSED
from .types import UUID as UUID''',
    '''from .types import SET as SET
from .types import STRING as STRING
from .types import Tuple as Tuple
from .types import UNPROCESSED as UNPROCESSED
from .types import UUID as UUID
from .types import FROZENSET as FROZENSET
from .types import SetParamType as SetParamType
from .types import FrozenSetParamType as FrozenSetParamType''')

with open('src/click/__init__.py', 'w') as f:
    f.write(content)

print('__init__.py updated')