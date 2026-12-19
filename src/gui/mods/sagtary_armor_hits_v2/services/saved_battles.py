"""The battles saved in the earlier sessions."""
from __future__ import absolute_import, division, print_function


def load_saved_battles(repository, archive, count, decisions):
    """Put the battles of the count newest files into memory, as the session starts."""
    battles = archive.load_newest(count)
    for battle in battles:
        repository.add(battle)
    decisions.debug('battles_loaded', extra={'server_time': None, 'data': {
        'arena_unique_ids': [battle.arena_unique_id for battle in battles]}})
