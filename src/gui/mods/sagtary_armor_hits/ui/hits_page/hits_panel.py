"""The hits panel under the battle selector: the hits of the selected battle, on the recorder and
by the recorder, in one list in time order, those that pass the filter.

The filter (queries/hit_filter.py) chooses the sides and the results; it is kept while the
client runs (HitsPanelSession): the page opened again and another battle show the same. The
friendly fire (a hit on an ally without damage) is left out unless the setting
show_friendly_fire shows it. The time of a hit is the time since the battle began or, with the
setting show_battle_timer_time, the time left, as the battle timer showed it. A click on a hit
chooses it, the arrows step through the hits shown; the chosen hit stays chosen while the
filter shows it, else the first one shown is. The page shows the chosen hit in the 3D scene too
(on_chosen).

The texts are the client's (ui/client_names.py) but the sides' names and the label of all hits
(ui/texts.py). Its script and style: components/HitsPanel/ of the page, with its parts.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ...queries.hit_filter import (ALL, ALL_HITS, result_counts, shown_rows, side_counts,
                                   stepped, visible_rows, with_result, with_side)
from ...queries.hit_rows import DEALT, RECEIVED, RESULTS, SIDES, hit_rows
from ..client_names import (all_text, hit_result_text, is_spg, shell_name, shell_text,
                            vehicle_class, vehicle_name)
from ..texts import text
from .fields_model import FieldsModel

# The class icons of the client's damage log by the vehicle's class tag.
_CLASS_ICONS = {'lightTank': 'light', 'mediumTank': 'middle', 'heavyTank': 'heavy',
                'AT-SPG': 'destroyer', 'SPG': 'art'}
_SIDE_TEXTS = {RECEIVED: 'received', DEALT: 'dealt'}


class HitModel(FieldsModel):
    """View model of a hit of the list.

    side: queries.hit_rows.SIDES. time: 'm:ss', since the battle began or left, by
    the setting; '' when not known. result: queries.hit_rows.RESULTS.
    isKill: the hit destroyed its target. damage: 0 without damage. shellText: the shell
    kind as the damage log shows it, shellName in full. shellMode: 'standard', 'calibrated', ''
    when not known. isSpgShell: an SPG's shell, its plate inverted like in the client's damage
    log. vehicleClass: the class icon ('light', 'middle', 'heavy', 'destroyer', 'art'),
    vehicleName and playerName: of the other player than the recorder; '' when not known.
    """

    FIELDS = (('side', ''), ('time', ''), ('result', ''), ('isKill', False), ('damage', 0),
              ('hasCrits', False), ('shellText', ''), ('shellName', ''),
              ('isGoldShell', False), ('shellMode', ''), ('isSpgShell', False),
              ('vehicleClass', ''), ('vehicleName', ''), ('playerName', ''))


class HitFilterItemModel(FieldsModel):
    """View model of a line of the filter's menu: a side or a result ('' for all of them), its
    name, how many hits it has, whether it is on."""

    FIELDS = (('id', ''), ('label', ''), ('count', 0), ('isOn', False))


class HitsPanelModel(ViewModel):
    """View model of the panel: shown with a battle; the label of all hits; the filter's sides
    and results (HitFilterItemModel); the hits (HitModel), the chosen one's index (-1 without
    one); whether a hit of the battle has a known shell mode (the list then has its column).

    Commands: onSideFilter({id}), onResultFilter({id}) of the filter's lines, onHit({index}) of a
    row, onStep({delta}) of the arrows.
    """

    def __init__(self):
        super(HitsPanelModel, self).__init__(properties=7, commands=4)

    def set_panel(self, is_visible, all_hits_label, sides, results, hits, selected_hit,
                  has_shell_modes):
        """Put the panel's values in place of those shown."""
        with self.transaction():
            self._setBool(0, is_visible)
            self._setString(1, all_hits_label)
            for index, models in ((2, sides), (3, results), (4, hits)):
                items = self._getArray(index)
                items.clear()
                for model in models:
                    items.addViewModel(model)
                items.invalidate()
            self._setNumber(5, selected_hit)
            self._setBool(6, has_shell_modes)

    def _initialize(self):
        super(HitsPanelModel, self)._initialize()
        self._addBoolProperty('isVisible', False)
        self._addStringProperty('allHitsLabel', '')
        self._addArrayProperty('sides', Array())
        self._addArrayProperty('results', Array())
        self._addArrayProperty('hits', Array())
        self._addNumberProperty('selectedHit', -1)
        self._addBoolProperty('hasShellModes', False)
        self.onSideFilter = self._addCommand('onSideFilter')
        self.onResultFilter = self._addCommand('onResultFilter')
        self.onHit = self._addCommand('onHit')
        self.onStep = self._addCommand('onStep')


class HitsPanelSession(object):
    """What the panel keeps while the client runs: the filter (queries.hit_filter.HitFilter)."""

    def __init__(self):
        self.hit_filter = ALL_HITS


def _time(seconds):
    if seconds is None:
        return ''
    seconds = int(seconds)
    return '%d:%02d' % (seconds // 60, seconds % 60)


def _hit_model(row, is_timer_time):
    kind = row.shell_kind
    other_type_cd = row.other_vehicle_type_cd
    attacker_type_cd = row.attacker_vehicle_type_cd
    other_class = None if other_type_cd is None else vehicle_class(other_type_cd)
    model = HitModel()
    model.set_fields({
        'side': row.side,
        'time': _time(row.time_left if is_timer_time else row.battle_time),
        'result': row.result,
        'isKill': row.is_kill,
        'damage': row.damage,
        'hasCrits': row.has_crits,
        'shellText': '' if kind is None else shell_text(kind),
        'shellName': '' if kind is None else shell_name(kind),
        'isGoldShell': bool(row.is_gold_shell),
        'shellMode': row.shell_mode or '',
        'isSpgShell': attacker_type_cd is not None and is_spg(attacker_type_cd),
        'vehicleClass': '' if other_class is None else _CLASS_ICONS[other_class],
        'vehicleName': '' if other_type_cd is None else vehicle_name(other_type_cd),
        'playerName': row.other_name or '',
    })
    return model


def _filter_items(items, chosen, labels, counts):
    # The menu's lines of a group: 'All' first, then its items; 'All' alone is on while all of
    # them are chosen.
    is_all = len(chosen) == len(items)
    models = []
    for item in (ALL,) + items:
        model = HitFilterItemModel()
        model.set_fields({
            'id': item,
            'label': labels[item],
            'count': counts[item],
            'isOn': is_all if item == ALL else not is_all and item in chosen,
        })
        models.append(model)
    return models


class HitsPanelPresenter(object):
    """Shows the hits of the selected battle in the panel's model and answers its commands.

    session: HitsPanelSession. settings: show_friendly_fire, show_battle_timer_time. items:
    services.interfaces.VehicleItems. on_chosen(row): called with the chosen hit
    (queries.hit_rows.HitRow, None without one) each time the panel is shown.
    """

    def __init__(self, model, session, settings, items, on_chosen):
        self._model = model
        self._session = session
        self._settings = settings
        self._items = items
        self._on_chosen = on_chosen
        # The rows of the battle's hits (queries.hit_rows.HitRow), None without a battle.
        self._rows = None
        # The hit_index of the chosen hit, None for the first one shown.
        self._chosen = None

    def show(self, battle):
        """Show the hits of the battle (models.battle.Battle); None hides the panel."""
        self._rows = None if battle is None else hit_rows(battle, self._items)
        self._chosen = None
        self._update()

    def show_settings(self):
        """Show the hits again after a change of the settings: the first one is chosen."""
        self._chosen = None
        self._update()

    def filter_side(self, args):
        """The command onSideFilter({id}): a click on a side's line ('' for all)."""
        self._session.hit_filter = with_side(self._session.hit_filter, args['id'])
        self._update()

    def filter_result(self, args):
        """The command onResultFilter({id}): a click on a result's line ('' for all)."""
        self._session.hit_filter = with_result(self._session.hit_filter, args['id'])
        self._update()

    def choose(self, args):
        """The command onHit({index}): a click on the row of the index among those shown."""
        self._chosen = self._shown()[int(args['index'])].hit_index
        self._update()

    def step(self, args):
        """The command onStep({delta}): to the hit delta rows after the chosen one, round the
        ends."""
        keys = [row.hit_index for row in self._shown()]
        self._chosen = stepped(keys, self._chosen, int(args['delta']))
        self._update()

    def _visible(self):
        return visible_rows(self._rows or [], self._settings.show_friendly_fire)

    def _shown(self):
        return shown_rows(self._visible(), self._session.hit_filter)

    def _update(self):
        hit_filter = self._session.hit_filter
        visible = self._visible()
        shown = self._shown()
        keys = [row.hit_index for row in shown]
        if self._chosen not in keys:
            self._chosen = keys[0] if keys else None
        chosen = shown[keys.index(self._chosen)] if keys else None
        everything = all_text()
        side_labels = {ALL: everything}
        side_labels.update((side, text(_SIDE_TEXTS[side])) for side in SIDES)
        result_labels = {ALL: everything}
        result_labels.update((result, hit_result_text(result)) for result in RESULTS)
        self._model.set_panel(
            is_visible=self._rows is not None,
            all_hits_label=text('all_hits'),
            sides=_filter_items(SIDES, hit_filter.sides, side_labels,
                                side_counts(visible, hit_filter)),
            results=_filter_items(RESULTS, hit_filter.results, result_labels,
                                  result_counts(visible, hit_filter)),
            hits=[_hit_model(row, self._settings.show_battle_timer_time) for row in shown],
            selected_hit=keys.index(self._chosen) if keys else -1,
            has_shell_modes=any(row.shell_mode for row in visible))
        self._on_chosen(chosen)
