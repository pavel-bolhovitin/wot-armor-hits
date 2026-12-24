"""What holds for a battle in any order of events the client can give."""
from __future__ import absolute_import, division, print_function

import json
import os

import pytest
from battle_recordings import read_events, recordings
from fakes import Mod, whole_battle
from hypothesis import given, settings
from hypothesis import strategies as st
from sagtary_armor_hits_v2.models.battle import Battle, vehicle_type_cd
from sagtary_armor_hits_v2.models.events import BattleResultsReceived, PlayersChanged

BY_TIME = ('battle_events', 'hit_directions', 'vehicle_ammo', 'damage_infos', 'shot_results',
           'other_vehicle_damaged_devices', 'vehicle_deaths')


def check_battle(battle):
    player_ids = [known.battle_player_id for known in battle.players]
    assert len(set(player_ids)) == len(player_ids)
    assert [known for known in battle.players if known.is_recorder] == [battle.players[0]]
    for player_id in player_ids:
        vehicles = [known for known in battle.vehicles if known.battle_player_id == player_id]
        for last, new in zip(vehicles, vehicles[1:]):
            types = {vehicle_type_cd(known.vehicle_descriptor) for known in (last, new)}
            assert len(types) == 2
            assert last.server_time <= new.server_time
    times = [snapshot.server_time for snapshot in battle.snapshots]
    assert all(last < new for last, new in zip(times, times[1:]))
    for snapshot in battle.snapshots:
        in_snapshot = [seen.battle_player_id for seen in snapshot.vehicles]
        assert len(set(in_snapshot)) == len(in_snapshot)
        assert set(in_snapshot) <= set(player_ids)
    for hit in battle.hits:
        assert hit.target_battle_player_id in player_ids
        assert hit.attacker_battle_player_id in player_ids + [0]
        assert player_ids[0] in (hit.target_battle_player_id, hit.attacker_battle_player_id)
        assert hit.server_time in times
    for name in BY_TIME:
        times = [record.server_time for record in getattr(battle, name)]
        assert times == sorted(times), name
    own = list(battle.battle_events) + list(battle.vehicle_ammo) + list(battle.damage_infos)
    assert {record.battle_player_id for record in own} <= {player_ids[0]}
    hit_players = {record.target_battle_player_id for record in battle.hit_directions}
    assert hit_players <= {player_ids[0]}
    assert Battle.from_dict(json.loads(json.dumps(battle.to_dict()))) == battle


@st.composite
def changed(draw, events):
    """The events as another run of the client could give them.

    The players are told twice or at another moment; the end is cut off: the client was closed.
    """
    result = []
    for event in events:
        change = 'same'
        if isinstance(event, PlayersChanged):
            change = draw(st.sampled_from(('same', 'twice', 'earlier')))
        # Nothing comes before the first event, AvatarReady.
        if change == 'earlier' and len(result) > 1:
            # The calls change places, not the times they come at.
            before = result.pop()
            result.append(event._replace(server_time=before.server_time))
            result.append(before._replace(server_time=event.server_time))
        else:
            result.extend([event] * (2 if change == 'twice' else 1))
    return result[:draw(st.integers(1, len(result)))]


SOURCES = [whole_battle] + [lambda path=path: read_events(path) for path in recordings()]
NAMES = ['whole_battle'] + [os.path.basename(path) for path in recordings()]


@pytest.mark.parametrize('source', SOURCES, ids=NAMES)
def test_any_battle_is_whole(source):
    original = source()

    @settings(deadline=None, max_examples=50)
    @given(changed(original))
    def check(events):
        mod = Mod()
        battle = mod.handle(*events)
        check_battle(battle)
        # The results come after the battle or after the player left it: the first result stays.
        team_result = battle.team_result
        mod.handle(BattleResultsReceived(battle.arena_unique_id, None, -1))
        assert battle.team_result == (team_result or 'lose')

    check()
