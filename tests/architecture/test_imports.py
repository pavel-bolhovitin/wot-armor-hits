# -*- coding: utf-8 -*-
"""Who imports whom: the table of v2-refactor-plan.md, "Правило зависимостей"."""
from __future__ import absolute_import, division, print_function

import ast
import os

import pytest
import sagtary_armor_hits_v2
from client_stubs import MODULES as CLIENT

PACKAGE = os.path.dirname(os.path.abspath(sagtary_armor_hits_v2.__file__))
MODS = os.path.dirname(PACKAGE)
ENTRY = '../mod_sagtary_armor_hits_v2.py'

PURE = {'abc', 'array', 'bisect', 'collections', 'copy', 'functools', 'itertools', 'math', 're'}
# {folder or file: (modules of the package, other modules)}.
ALLOWED = {
    'models': ({'models'}, PURE),
    'services': ({'models', 'services'}, PURE | {'logging'}),
    'storage': ({'models', 'services.interfaces', 'storage'},
                PURE | {'io', 'json', 'logging', 'logging.handlers', 'os', 'time'}),
    'game': ({'models.events', 'services.event_bus', 'game'},
             PURE | set(CLIENT) | {'logging', 'operator', 'time'}),
    'queries': ({'models', 'services.interfaces', 'queries'}, PURE),
    'ui': ({'game.error_boundary', 'queries', 'services.interfaces', 'ui'},
           PURE | set(CLIENT) | {'importlib'}),
    'app.py': ({'config', 'game', 'models', 'services', 'storage', 'ui'}, PURE | {'logging'}),
    'config.py': (set(), set()),
    '__init__.py': (set(), set()),
}


def python_files(folder):
    for current, _, names in os.walk(folder):
        for name in names:
            if name.endswith('.py'):
                yield os.path.relpath(os.path.join(current, name), folder).replace(os.sep, '/')


def parse(path):
    with open(path) as source:
        return ast.parse(source.read())


def is_module(parts):
    path = os.path.join(PACKAGE, *parts)
    return os.path.isdir(path) or os.path.isfile(path + '.py')


def imports(path, module=''):
    """The imported modules: (the package's own, others); module is the path in the package."""
    own, other = set(), set()
    for node in ast.walk(parse(path)):
        if isinstance(node, ast.Import):
            other.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level:
            folders = module.split('/')[:-1]
            parts = folders[:len(folders) - node.level + 1]
            parts += node.module.split('.') if node.module else []
            for alias in node.names:
                name = parts + [alias.name]
                own.add('.'.join(name if is_module(name) else parts))
        elif isinstance(node, ast.ImportFrom) and node.module != '__future__':
            other.add(node.module)
    return own, other


def is_in(name, modules):
    return any(name == module or name.startswith(module + '.') for module in modules)


@pytest.mark.parametrize('module', sorted(python_files(PACKAGE)))
def test_imports(module):
    own_allowed, other_allowed = ALLOWED[module.split('/')[0]]
    own, other = imports(os.path.join(PACKAGE, module), module)
    assert [name for name in own if not is_in(name, own_allowed)] == []
    assert other - other_allowed == set()


def test_the_entry_module_imports_only_the_package():
    own, other = imports(os.path.join(PACKAGE, ENTRY))
    assert (own, other) == (set(), {'logging', 'gui.mods.sagtary_armor_hits_v2.app'})


def test_version_1_does_not_import_version_2():
    version_1 = os.path.join(MODS, 'sagtary_armor_hits')
    paths = [os.path.join(version_1, name) for name in python_files(version_1)]
    for path in paths + [os.path.join(MODS, 'mod_sagtary_armor_hits.py')]:
        _, other = imports(path)
        assert [name for name in other if 'sagtary_armor_hits_v2' in name] == [], path


@pytest.mark.parametrize('module', sorted(python_files(PACKAGE)) + [ENTRY])
def test_errors_are_caught_only_at_the_boundary(module):
    tree = parse(os.path.join(PACKAGE, module))
    catches = any(isinstance(node, ast.TryExcept) for node in ast.walk(tree))
    assert catches == (module in ('game/error_boundary.py', ENTRY))
