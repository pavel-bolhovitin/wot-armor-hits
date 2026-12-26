"""Path to the mod's package, the stubs of the client's modules, shared fixtures."""
from __future__ import absolute_import, division, print_function

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in ('tests', 'tools', os.path.join('src', 'gui', 'mods')):
    sys.path.insert(0, os.path.join(ROOT, folder))

import client_stubs  # noqa: E402 (needs the path above)

client_stubs.install()


def pytest_addoption(parser):
    parser.addoption('--update-expected', action='store_true',
                     help='write the .expected.json files of the recordings again')


@pytest.fixture
def client():
    """The stub of the client with a battle of three players, not entered yet."""
    return client_stubs.Client()


@pytest.fixture
def game_folder(tmpdir, monkeypatch):
    """An empty working directory: the mod's paths are relative to the game folder."""
    monkeypatch.chdir(tmpdir)
    return tmpdir
