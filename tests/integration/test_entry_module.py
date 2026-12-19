"""mod_sagtary_armor_hits_v2.py as the client loads it: gui.mods.mod_sagtary_armor_hits_v2."""
from __future__ import absolute_import, division, print_function

import importlib
import os
import sys
import types

import pytest
import sagtary_armor_hits_v2
from client_stubs import PlayerAvatar, Vehicle

NAME = 'gui.mods.mod_sagtary_armor_hits_v2'
MODS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(sagtary_armor_hits_v2.__file__)))


# The modules taken out of sys.modules. Python 2 clears the globals of a module nobody refers to,
# and logging closes the trace's handlers once more at exit, by the code of these modules.
forgotten = []


def forget_mods():
    for name in [name for name in sys.modules
                 if name == 'gui.mods' or name.startswith('gui.mods.')]:
        forgotten.append(sys.modules.pop(name))


@pytest.fixture
def gui_mods(client, game_folder):
    """The client's package gui.mods with the mod in it, in the stub of gui."""
    forget_mods()
    mods = sys.modules['gui.mods'] = sys.modules['gui'].mods = types.ModuleType('gui.mods')
    mods.__path__ = [MODS_DIR]
    yield
    forget_mods()


def messages(caplog):
    return [record.getMessage() for record in caplog.records]


def test_a_battle(gui_mods, client, caplog):
    entry = importlib.import_module(NAME)
    assert client.player_events.onAvatarReady == []
    entry.init()
    client.play_battle()
    entry.fini()
    assert client.player_events.onAvatarReady == []
    assert messages(caplog) == []


def test_the_import_fails(gui_mods, client, caplog):
    sys.modules['gui.mods.sagtary_armor_hits_v2'] = types.ModuleType('empty')
    entry = importlib.import_module(NAME)
    entry.init()
    entry.fini()
    assert messages(caplog) == ['import failed: the mod is off']


def test_the_start_fails(gui_mods, client, caplog, monkeypatch):
    entry = importlib.import_module(NAME)
    monkeypatch.delattr(PlayerAvatar, 'resetVehicleAmmo')
    original = vars(Vehicle)['showDamageFromShot']
    entry.init()
    assert messages(caplog) == ['init failed: the mod is off']
    assert vars(Vehicle)['showDamageFromShot'] is original
    assert client.player_events.onAvatarReady == []
    entry.fini()
    assert len(caplog.records) == 1


def test_the_stop_fails(gui_mods, client, caplog, monkeypatch):
    entry = importlib.import_module(NAME)
    entry.init()
    monkeypatch.delattr(entry.App, 'stop')
    entry.fini()
    assert messages(caplog) == ['fini failed']
    monkeypatch.undo()
    entry.fini()
