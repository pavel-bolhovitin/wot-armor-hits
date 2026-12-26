"""One function for each event. What it needs besides the event is bound to it in app.py.

decisions is the logger of what the mod decided; its lines are only in the trace.
"""
from __future__ import absolute_import, division, print_function

from ..models.battle import Battle, HitDirection, VehicleDeath
from ..models.hits import EXPLOSION, SHOT, ExplosionHit, ShotHit
from .interfaces import Saving


def _log_decision(decisions, name, event):
    decisions.debug(name, extra={'server_time': event.server_time,
                                 'data': {'arena_unique_id': event.arena_unique_id}})


def _save_to_file(event, battle, archive, settings, group_of, decisions):
    saving = settings.battle_modes[group_of(battle.arena_gui_type)]
    if saving == Saving.FILE and not battle.is_replay:
        archive.save(battle)
        _log_decision(decisions, 'battle_saved', event)


def handle_avatar_ready(event, repository, decisions):
    """Start the battle the player entered."""
    repository.add(Battle.start(
        client_version=event.client_version,
        client_realm=event.client_realm,
        arena_unique_id=event.arena_unique_id,
        arena_type_id=event.arena_type_id,
        arena_gui_type=event.arena_gui_type,
        is_replay=event.is_replay,
        recorder_id=event.recorder_id,
        players=event.players,
        server_time=event.server_time))
    _log_decision(decisions, 'battle_started', event)


def handle_arena_period_changed(event, repository):
    """Take the battle's start or end."""
    repository.get(event.arena_unique_id).change_period(
        event.period, event.period_end_time, event.period_length, event.server_time,
        event.wall_time)


def _see_players(battle, event):
    for seen in event.players:
        battle.see_player(seen, event.server_time)


def handle_players_changed(event, repository):
    """Update the players and their vehicles."""
    _see_players(repository.get(event.arena_unique_id), event)


def handle_shot_damage_shown(event, repository):
    """Add the hit of a shell and the snapshot at it."""
    battle = repository.get(event.arena_unique_id)
    _see_players(battle, event)
    battle.add_shot_hit(ShotHit(
        kind=SHOT,
        server_time=event.server_time,
        target_battle_player_id=event.target_battle_player_id,
        attacker_battle_player_id=event.attacker_battle_player_id,
        hit_points=event.hit_points,
        effects_index=event.effects_index,
        prefab_eff_index=event.prefab_eff_index,
        damage=event.damage,
        damage_factor=event.damage_factor,
        last_material_is_shield=event.last_material_is_shield,
        shell_velocity=event.shell_velocity,
        gun_installation_index=event.gun_installation_index))
    battle.add_snapshot(event.server_time, event.snapshot)


def handle_explosion_damage_shown(event, repository):
    """Add the hit of a burst and the snapshot at it."""
    battle = repository.get(event.arena_unique_id)
    _see_players(battle, event)
    battle.add_explosion_hit(ExplosionHit(
        kind=EXPLOSION,
        server_time=event.server_time,
        target_battle_player_id=event.target_battle_player_id,
        attacker_battle_player_id=event.attacker_battle_player_id,
        center_x=event.center_x,
        center_y=event.center_y,
        center_z=event.center_z,
        effects_index=event.effects_index,
        damage=event.damage,
        damage_factor=event.damage_factor,
        gun_installation_index=event.gun_installation_index))
    battle.add_snapshot(event.server_time, event.snapshot)


def handle_battle_events_received(event, repository):
    """Add the battle events of the player's vehicle."""
    repository.get(event.arena_unique_id).add_battle_events(
        event.server_time, event.battle_player_id, event.events)


def handle_hit_direction_shown(event, repository):
    """Add the direction of a hit on the player's vehicle."""
    repository.get(event.arena_unique_id).add_hit_direction(HitDirection(
        server_time=event.server_time,
        hit_dir_yaw=event.hit_dir_yaw,
        attacker_battle_player_id=event.attacker_battle_player_id,
        damage=event.damage,
        crits=event.crits,
        is_blocked=event.is_blocked,
        is_shell_he=event.is_shell_he,
        target_battle_player_id=event.target_battle_player_id,
        attack_reason_id=event.attack_reason_id))


def handle_ammo_changed(event, repository):
    """Add the ammo slots of the player's vehicle."""
    repository.get(event.arena_unique_id).add_vehicle_ammo(
        event.server_time, event.battle_player_id, event.ammo)


def handle_damage_info_changed(event, repository):
    """Add the changed modules and crew of the player's vehicle."""
    repository.get(event.arena_unique_id).add_damage_infos(
        event.server_time, event.battle_player_id, event.damage_infos)


def handle_shot_results_shown(event, repository):
    """Add what the player's shot did."""
    repository.get(event.arena_unique_id).add_shot_results(event.server_time, event.results)


def handle_other_vehicle_damaged_devices_shown(event, repository):
    """Add the damaged modules of the vehicle the player aims at."""
    repository.get(event.arena_unique_id).add_other_vehicle_damaged_devices(
        event.server_time, event.target_battle_player_id, event.damaged_extras,
        event.destroyed_extras)


def handle_vehicle_destroyed(event, repository):
    """Add the vehicle the player destroyed."""
    repository.get(event.arena_unique_id).add_vehicle_death(VehicleDeath(
        server_time=event.server_time,
        battle_player_id=event.battle_player_id,
        health=event.health,
        attacker_battle_player_id=event.attacker_battle_player_id,
        attack_reason_id=event.attack_reason_id))


def handle_round_finished(event, repository):
    """Set the battle's result."""
    repository.get(event.arena_unique_id).finish_round(event.winner_team)


def handle_avatar_left(event, repository, archive, settings, group_of, decisions):
    """Keep the battle the way its group of modes is kept; a replay always stays in memory."""
    battle = repository.get(event.arena_unique_id)
    saving = settings.battle_modes[group_of(battle.arena_gui_type)]
    if saving == Saving.OFF and not battle.is_replay:
        repository.remove(event.arena_unique_id)
    _save_to_file(event, battle, archive, settings, group_of, decisions)


def handle_battle_results_received(event, repository, archive, settings, group_of, decisions):
    """Set the result of a battle in memory and write its file again.

    The results of a battle that is not in memory (of an earlier session, put out, not kept) are
    nothing wrong.
    """
    if not repository.has(event.arena_unique_id):
        _log_decision(decisions, 'results_without_battle', event)
        return
    battle = repository.get(event.arena_unique_id)
    battle.apply_results(event.is_winner)
    _save_to_file(event, battle, archive, settings, group_of, decisions)
