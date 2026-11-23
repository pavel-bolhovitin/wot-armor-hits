# -*- coding: utf-8 -*-
"""Players: the players of a battle the recorder met, once each, in the order met: the recorder, whose client records
the battle (in a replay, the player recorded), and each player who hit the recorder or was hit by it (a shot or an
explosion, hits.py). Hits of two other players add none: their ids may have no player here.

A player is the client's arena vehicleID, the same for the whole battle through deaths, respawns and vehicle changes
(.claude/rules/battle-modes.md); the player's vehicle is not the player's data. The data can change in the battle (a
platoon made by an invitation accepted in it, a name or a clan the client did not know yet): the player's record is
updated in place (battle.Battle.setPlayer).

Each function makes one record from all its fields, in the file's order: a field missing or unknown is a TypeError."""
from collections import OrderedDict


def player(battlePlayerId, isRecorder, name, clanAbbrev, team, platoon):
    # A player as the client knows it at a read; a value the client does not know is None.
    fields = [('battlePlayerId', battlePlayerId)]   # the client's arena vehicleID
    if isRecorder:
        fields.append(('isRecorder', True))         # only on the recorder's record
    fields.extend((
        # arena.vehicles[vehicleID]:
        ('name', name),                             # STRING, a bot's as the client processes it
        ('clanAbbrev', clanAbbrev),                 # STRING, '' for none
        ('team', team),                             # INT8
        # arenaDP.getVehicleInfo(vehicleID):
        ('platoon', platoon),                       # squadIndex: the platoon's number in the team as the players panel
                                                    # shows it, 1, 2, ...; 0 for none, also in a mode without platoons
    ))
    return OrderedDict(fields)
