"""Own CPython-process cycle/retention observations, not Kotlin or JVM behavior."""
import gc
import json
import platform
import sys
import sysconfig
import weakref


def run():
    observations = []
    def check(ok, description):
        if not ok:
            raise AssertionError(description)
        observations.append(description)
    class Node:
        pass
    was_enabled = gc.isenabled()
    try:
        gc.collect()
        gc.disable()  # Only this newly launched interpreter, restored below.
        ordinary = Node()
        ordinary_weak = weakref.ref(ordinary)
        del ordinary
        check(ordinary_weak() is None, 'ordinary CPython object released without cyclic collector')
        first, second = Node(), Node()
        first.next, second.next = second, first
        cycle_weak = weakref.ref(first)
        del first, second
        check(cycle_weak() is not None, 'unreachable strong cycle persists with automatic cyclic GC disabled')
        gc.collect()
        check(cycle_weak() is None, 'explicit cyclic collection clears unreachable cycle')
        keeper = [Node()]
        kept_weak = weakref.ref(keeper[0])
        gc.collect()
        check(kept_weak() is not None, 'application keeper retains a logically unneeded object')
        keeper.clear()
        check(kept_weak() is None, 'clearing final ordinary strong owner releases referent in this CPython run')
        node = Node()
        token = weakref.ref(node)
        borrowed = token()
        del node
        check(token() is borrowed, 'promoted temporary strong reference keeps weak target usable')
        del borrowed
        check(token() is None, 'weak handle alone does not retain object')
    finally:
        if was_enabled:
            gc.enable()
        else:
            gc.disable()
    check(gc.isenabled() == was_enabled, 'automatic collector setting restored in owned process')
    return {'implementation': platform.python_implementation(), 'version': platform.python_version(),
            'GIL_enabled': getattr(sys, '_is_gil_enabled', lambda: None)(),
            'Py_GIL_DISABLED_build': sysconfig.get_config_var('Py_GIL_DISABLED'),
            'checks': len(observations), 'assertions': observations,
            'scope': 'Observed conventional CPython reference counting plus cycle collection. No general tracing/GC deadline, free-threaded Python, KotlinNative or memory-return-to-OS claim.'}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
