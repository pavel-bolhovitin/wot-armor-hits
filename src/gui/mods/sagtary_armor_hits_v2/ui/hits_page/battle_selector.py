"""The battle selector: the card of the selected battle, and the list of the battles under it,
the newest first, a row for each day. A battle chosen in the list is the selected one: the page
shows its hits. At the list's end a button reads older battles from the files while there are any.

The card and a battle of the list show the map, the result when it is known, the recorder's
vehicle (the first it had, and how many more) and the time. A map the client does not have (a
battle of another version of the game) is a black box without a name. The texts are the client's
(ui/client_names.py). The battle's id goes to the page as a string: it does not fit a JavaScript
number. Its script and style: components/BattleSelector/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ..client_names import (day, has_vehicle_type, map_image, map_name, result_text,
                            show_more_text, time_of_day, vehicle_name)
from ..texts import text
from .fields_model import FieldsModel


class BattleModel(FieldsModel):
    """View model of a battle of the list."""

    FIELDS = (('id', ''), ('mapName', ''), ('mapImage', ''), ('vehicleName', ''), ('day', ''),
              ('time', ''), ('result', ''), ('resultText', ''))


class BattleSelectorModel(ViewModel):
    """View model of the selector: the battles, the selected one's id, the text without battles,
    the text of the button for more battles, '' without it; the commands onSelect({id}) of a
    battle chosen in the list, onShowMore() of the button."""

    def __init__(self):
        super(BattleSelectorModel, self).__init__(properties=4, commands=2)

    def set_battles(self, battles, empty_title, more_text):
        """Put the battles (BattleModel) in place of those shown."""
        with self.transaction():
            items = self._getArray(0)
            items.clear()
            for battle in battles:
                items.addViewModel(battle)
            items.invalidate()
            self._setString(2, empty_title)
            self._setString(3, more_text)

    def set_selected_id(self, selected_id):
        """Select the battle of the id; '' for none."""
        self._setString(1, selected_id)

    def _initialize(self):
        super(BattleSelectorModel, self)._initialize()
        self._addArrayProperty('battles', Array())
        self._addStringProperty('selectedId', '')
        self._addStringProperty('emptyTitle', '')
        self._addStringProperty('moreText', '')
        self.onSelect = self._addCommand('onSelect')
        self.onShowMore = self._addCommand('onShowMore')


def _vehicle_name(type_cds):
    # The first one the client has; '' without one.
    names = [vehicle_name(type_cd) for type_cd in type_cds if has_vehicle_type(type_cd)]
    if not names:
        return ''
    name = names[0]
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
    """Shows the battles in the selector's model, the newest one selected, and selects the one
    chosen in the list.

    on_selected(arena_unique_id): called with the selected battle's id, None without battles.
    """

    def __init__(self, model, on_selected):
        self._model = model
        self._on_selected = on_selected

    def show(self, battles, more_count):
        """Show the battles (queries.battle_list.BattleListItem), the newest first; select the
        newest. more_count: how many the button for more battles would add, 0 without it."""
        self.update(battles, more_count)
        self._select(battles[0].arena_unique_id if battles else None)

    def update(self, battles, more_count):
        """Show the battles as show() does, the selected one stays."""
        self._model.set_battles([_battle_model(battle) for battle in battles], text('no_battles'),
                                show_more_text(more_count) if more_count else '')

    def select(self, args):
        """The command onSelect({id}): the battle of the id is chosen in the list."""
        self._select(int(args['id']))

    def _select(self, arena_unique_id):
        self._model.set_selected_id('' if arena_unique_id is None else str(arena_unique_id))
        self._on_selected(arena_unique_id)
