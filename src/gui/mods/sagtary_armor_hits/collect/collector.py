# -*- coding: utf-8 -*-
"""Collector: the collect layer as one part for the entry module: its collectors, one module per entity of
store/, started and stopped together.

Version 2, beside the current code (data/): it shares only the hooks of the client's methods (data/hooks.py) with it
and writes files of its own; nothing reads them yet.

- battle.py: the battles of the session in the store (store/battles.BattleStore) and their files;
- players.py: the players of the arena's list, their platoons updated in the battle, and their vehicles (vehicles.py);
- hits.py: the hits, on every vehicle the client sees;
- tracers.py: the tracers, of every shell the client sees.
Each hook has its own handler, which gives the raw data of its call to the event log (event_log.py) first, then adds
its record to the battle the player is in (current_battle.py) as the client gave it: no conversion.
"""
from gui.mods.sagtary_armor_hits.collect.battle import BattleCollector
from gui.mods.sagtary_armor_hits.collect.hits import HitCollector
from gui.mods.sagtary_armor_hits.collect.players import PlayerCollector
from gui.mods.sagtary_armor_hits.collect.tracers import TracerCollector


class Collector(object):

    def __init__(self, hooks, store, files, eventLog, isSaved):
        # hooks: data/hooks.ClientHooks; store: store/battles.BattleStore; files: store/battle_file.BattleFiles;
        # eventLog: event_log.EventLog; isSaved(arenaGuiType): whether the battles of the kind are written to their
        # files.
        self._parts = (
            BattleCollector(store, files, eventLog, isSaved),
            PlayerCollector(eventLog, store),
            HitCollector(hooks, eventLog, store),
            TracerCollector(hooks, eventLog, store),
        )

    def install(self):
        for part in self._parts:
            part.install()

    def uninstall(self):
        for part in reversed(self._parts):
            part.uninstall()
