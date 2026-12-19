"""The client's codes in the records of a battle, copied from the client: the mod works with the
current client only (common/constants.py, common/BattleFeedbackCommon.py).
"""
from __future__ import absolute_import, division, print_function

# VEHICLE_HIT_FLAGS: bits of shot_results[].hit_flags.
VEHICLE_KILLED = 1
ATTACK_IS_EXTERNAL_EXPLOSION = 2097152
# IS_ANY_DAMAGE_MASK: MATERIAL_WITH_POSITIVE_DF_PIERCED_BY_PROJECTILE,
# MATERIAL_WITH_POSITIVE_DF_PIERCED_BY_EXPLOSION, DEVICE_PIERCED_BY_PROJECTILE,
# DEVICE_PIERCED_BY_EXPLOSION, MATERIAL_WITH_POSITIVE_DF_NOT_PIERCED_WITH_DAMAGE_BY_PROJECTILE.
IS_ANY_DAMAGE_MASK = 16 | 8192 | 256 | 32768 | 33554432
# A module damaged: DEVICE_DAMAGED_BY_PROJECTILE, CHASSIS_DAMAGED_BY_PROJECTILE,
# GUN_DAMAGED_BY_PROJECTILE, DEVICE_DAMAGED_BY_EXPLOSION, CHASSIS_DAMAGED_BY_EXPLOSION,
# GUN_DAMAGED_BY_EXPLOSION.
MODULE_DAMAGED = 1024 | 2048 | 4096 | 65536 | 131072 | 262144

# VEHICLE_HIT_EFFECT of hit_points[].hit_effect_code: RICOCHETS, PIERCED_HITS.
RICOCHETS = (1, 2)
PIERCED_HITS = (0, 4, 5, 6)

# The indexes of DAMAGE_INFO_CODES of a shell (damage_infos[].damage_index):
# DEVICE_CRITICAL_AT_SHOT, DEVICE_DESTROYED_AT_SHOT, TANKMAN_HIT_AT_SHOT,
# DEATH_FROM_DEVICE_EXPLOSION_AT_SHOT, DEATH_FROM_SHOT, DEATH_FROM_INACTIVE_CREW_AT_SHOT.
SHOT_DAMAGE_INFO_CODES = (3, 4, 7, 8, 25, 26)

# BATTLE_EVENT_TYPE of battle_events[].event_type.
TANKING = 5
CRIT = 6
DAMAGE = 7
RECEIVED_CRIT = 9
RECEIVED_DAMAGE = 10
# The events of hits on the recorder; the others are of the recorder's hits.
RECEIVED_EVENTS = (TANKING, RECEIVED_CRIT, RECEIVED_DAMAGE)
CRITS_EVENTS = (CRIT, RECEIVED_CRIT)

# SHELL_TYPES_LIST: the shell kinds by their index (hit_points[].shell_type).
SHELL_KINDS = ('HOLLOW_CHARGE', 'HIGH_EXPLOSIVE', 'ARMOR_PIERCING', 'ARMOR_PIERCING_HE',
               'ARMOR_PIERCING_CR', 'SMOKE')
HIGH_EXPLOSIVE = SHELL_KINDS.index('HIGH_EXPLOSIVE')
# BATTLE_LOG_SHELL_TYPES of the events by the index of SHELL_TYPES_LIST: HE_MODERN,
# HE_LEGACY_STUN, HE_LEGACY_NO_STUN for HIGH_EXPLOSIVE.
LOG_SHELL_TYPES = {0: (0,), 1: (5, 6, 7), 2: (1,), 3: (2,), 4: (3,), 5: (4,)}

# BATTLE_LOG_MECHANIC_SHOT of the events: the shell params switcher's standard and calibrated
# shells.
SHELL_SWITCHER_NOT_CHARGED = 1
SHELL_SWITCHER_CHARGED = 2


def event_value(event):
    """The value of the battle event (BATTLE_EVENT_TYPE.unpackDamage, unpackCrits): the damage,
    the crits."""
    return event.details >> (24 if event.event_type in CRITS_EVENTS else 25) & 65535


def event_attack_reason(event):
    """The attack reason of the battle event; 0 is a shell."""
    return event.details >> (16 if event.event_type in CRITS_EVENTS else 17) & 255


def event_shell_type(event):
    """The BATTLE_LOG_SHELL_TYPES of the event's shell; 127 (NONE_SHELL_TYPE) when not told."""
    return event.details >> 9 & 127


def event_shell_is_gold(event):
    """1 when the event's shell is a premium one, else 0."""
    return event.details >> 8 & 1


def event_mechanic_shot(event):
    """The BATTLE_LOG_MECHANIC_SHOT of the event's shot."""
    return event.details >> (49 if event.event_type in CRITS_EVENTS else 51) & 31
