"""The battles on disk: those saved in the earlier sessions, the player's saves and deletes."""
from __future__ import absolute_import, division, print_function


def load_saved_battles(repository, archive, count, decisions):
    """Put the battles of the count newest files into memory, as the session starts."""
    battles = archive.load_newest(count)
    for battle in battles:
        repository.add(battle)
    decisions.debug('battles_loaded', extra={'server_time': None, 'data': {
        'arena_unique_ids': [battle.arena_unique_id for battle in battles]}})


class BattleFiles(object):
    """The player's actions on the battle files: save a battle of memory to its file, delete all
    the battles, in memory and on disk (the files are read at the start, so a battle left on disk
    would come back)."""

    def __init__(self, repository, archive):
        self._repository = repository
        self._archive = archive

    def save(self, arena_unique_id):
        """Write the battle of memory to its file; return the file's full path."""
        return self._archive.save(self._repository.get(arena_unique_id))

    def has_battles(self):
        """Tell whether memory has a battle."""
        return bool(self._repository.all())

    def delete_all(self):
        """Delete the battle files and the battles of memory."""
        self._archive.delete_all()
        for battle in self._repository.all():
            self._repository.remove(battle.arena_unique_id)
