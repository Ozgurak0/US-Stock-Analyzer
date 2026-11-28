"""Thread-safe bounded TTL cache, independent of Streamlit worker context."""
from collections import OrderedDict
from copy import deepcopy
from functools import wraps
from threading import Lock
from time import monotonic


def ttl_cache(seconds, maxsize=64):
    def decorate(func):
        entries = OrderedDict()
        lock = Lock()
        @wraps(func)
        def wrapped(*args):
            with lock:
                item = entries.get(args)
                if item is not None and monotonic() - item[0] < seconds:
                    entries.move_to_end(args)
                    return deepcopy(item[1])
            result = func(*args)
            with lock:
                entries[args] = (monotonic(), deepcopy(result))
                entries.move_to_end(args)
                while len(entries) > maxsize:
                    entries.popitem(last=False)
            return result
        return wrapped
    return decorate
