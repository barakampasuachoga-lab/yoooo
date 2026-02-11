import sys
if sys.version_info >= (3, 12):
    import collections
    import collections.abc
    collections.Callable = collections.abc.Callable
    collections.Mapping = collections.abc.Mapping
    collections.MutableMapping = collections.abc.MutableMapping
    collections.Iterable = collections.abc.Iterable
    collections.MutableSet = collections.abc.MutableSet
    collections.MutableSequence = collections.abc.MutableSequence