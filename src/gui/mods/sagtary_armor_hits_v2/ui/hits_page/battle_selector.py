"""The battle selector: the card of the selected battle, and the list of the battles under it,
the newest first, a row for each day. Choosing a battle in the list does nothing yet.

The card and a battle of the list show the map, the result when it is known, the recorder's
vehicle (the first it had, and how many more) and the time. The texts are the client's
(ui/client_names.py). The battle's id goes to the page as a string: it does not fit a JavaScript
number. Its script and style: components/BattleSelector/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ..client_names import day, map_image, map_name, result_text, time_of_day, vehicle_name
from ..texts import text

# The fields of a battle of the list, as the page reads them.
_BATTLE_FIELDS = ('id', 'mapName', 'mapImage', 'vehicleName', 'day', 'time', 'result',
                  'resultText')


class BattleModel(ViewModel):
    """View model of a battle of the list."""

    def __init__(self):
        super(BattleModel, self).__init__(properties=len(_BATTLE_FIELDS))

    def set_fields(self, fields):
        """Set the fields: {name of _BATTLE_FIELDS: text}."""
        for name, value in fields.items():
            self._setString(_BATTLE_FIELDS.index(name), value)

    def _initialize(self):
        super(BattleModel, self)._initialize()
        for name in _BATTLE_FIELDS:
            self._addStringProperty(name, '')


class BattleSelectorModel(ViewModel):
    """View model of the selector: the battles, the selected one's id, the text without
    battles."""

    def __init__(self):
        super(BattleSelectorModel, self).__init__(properties=3)

    def set_battles(self, battles, selected_id, empty_title):
        """Put the battles (BattleModel) in place of those shown."""
        with self.transaction():
            items = self._getArray(0)
            items.clear()
            for battle in battles:
                items.addViewModel(battle)
            items.invalidate()
            self._setString(1, selected_id)
            self._setString(2, empty_title)

    def _initialize(self):
        super(BattleSelectorModel, self)._initialize()
        self._addArrayProperty('battles', Array())
        self._addStringProperty('selectedId', '')
        self._addStringProperty('emptyTitle', '')


def _vehicle_name(type_cds):
    if not type_cds:
        return ''
    name = vehicle_name(type_cds[0])
    return name if len(type_cds) == 1 else '%s (+%d)' % (name, len(type_cds) - 1)


def _battle_model(battle):
    started_at = battle.started_at
    model = BattleModel()
    model.set_fields({
        'id': str(battle.arena_unique_id),
        'mapName': map_name(battle.arena_type_id),
        'mapImage': map_image(battle.arena_type_id),
        'vehicleName': _vehicle_name(battle.vehicle_type_cds),
        'day': '' if started_at is None else day(started_at),
        'time': '' if started_at is None else time_of_day(started_at),
        'result': battle.team_result or '',
        'resultText': result_text(battle.team_result),
    })
    return model


class BattleSelectorPresenter(object):
    """Shows the battles in the selector's model; the newest one is selected."""

    def __init__(self, model):
        self._model = model

    def show(self, battles):
        """Show the battles (queries.battle_list.BattleListItem), the newest first."""
        selected_id = str(battles[0].arena_unique_id) if battles else ''
        self._model.set_battles([_battle_model(battle) for battle in battles], selected_id,
                                text('no_battles'))
