import functools
from typing import Callable


def cache_result(func: Callable) -> Callable:
    """Memoize a function's return value so repeated calls with the same
    arguments don't redo expensive work (e.g. recomputing prices)."""

    _cache = {}

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        key = args
        if key not in _cache:
            _cache[key] = func(*args, **kwargs)
        return _cache[key]

    wrapper.clear_cache = _cache.clear
    return wrapper
