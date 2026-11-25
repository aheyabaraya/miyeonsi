#!/usr/bin/env python3
"""CLI entry for the agent result queue: packet | ingest | review.

This file lives next to the `agentq/` package. When run as a script it loads the
package by path so the two names do not shadow each other.
"""
import importlib.util, pathlib, sys


def _package():
    pkg_dir = pathlib.Path(__file__).resolve().parent / 'agentq'
    existing = sys.modules.get('agentq')
    init = pkg_dir / '__init__.py'
    if existing is not None and getattr(existing, '__file__', None) and pathlib.Path(existing.__file__).resolve() == init.resolve():
        return existing
    spec = importlib.util.spec_from_file_location(
        'agentq', init, submodule_search_locations=[str(pkg_dir)],
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules['agentq'] = mod
    spec.loader.exec_module(mod)
    return mod


def main(argv=None, **kwargs):
    return _package().main(argv, **kwargs)


if __name__ == '__main__':
    sys.exit(main())
