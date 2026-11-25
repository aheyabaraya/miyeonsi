#!/usr/bin/env python3
"""CLI entry for the authoring database tool.

This file lives next to the `yeardb/` package. When run as a script it loads the
package by path so the two names do not shadow each other.
"""
import importlib.util, pathlib, sys


def _package():
    pkg_dir = pathlib.Path(__file__).resolve().parent / 'yeardb'
    existing = sys.modules.get('yeardb')
    init = pkg_dir / '__init__.py'
    if existing is not None and getattr(existing, '__file__', None) and pathlib.Path(existing.__file__).resolve() == init.resolve():
        return existing
    spec = importlib.util.spec_from_file_location(
        'yeardb', init, submodule_search_locations=[str(pkg_dir)],
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules['yeardb'] = mod
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    return _package().main(argv)


if __name__ == '__main__':
    sys.exit(main())
