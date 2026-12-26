"""The settings menu right of the battle selector, from top to bottom:

- the title, the client's;
- the settings on or off: a click turns one over (show_battle_timer_time with a note on
  the two times of a hit, show_button_in_mods_menu with one: it takes effect after a restart);
- how the battles of each group of modes are kept (services.interfaces.Saving), chosen in a list
  of the group's row;
- the actions on the battle files: save the selected battle to its file (none without a selected
  battle), delete all the battles, in memory and on disk (none without battles; the page asks
  first, with the client's choices); a client message (its popup at the bottom right) tells it is
  done, none when a file could not be deleted;
- the mod page: a bug or an idea, the like, the link, which opens the page in the system browser
  as the client opens its external links.

A change of a setting writes the settings file. The texts are the mod's (ui/texts.py) where the
client has none. Its script and style: components/SettingsButton/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel
from gui import SystemMessages
from gui.shared.notifications import NotificationPriorityLevel
from helpers import dependency
from skeletons.gui.game_control import IExternalLinksController

from ...services.interfaces import Saving
from ..client_names import delete_choices, settings_title
from ..texts import MOD_PAGE_SITE, MOD_PAGE_URL, NAME, text
from .fields_model import FieldsModel

# The settings on or off, in the menu's order: (the setting's field and text, its note's text).
_FLAGS = (('show_battle_timer_time', 'battle_timer_time_note'), ('show_friendly_fire', None),
          ('show_button_in_mods_menu', 'restart_required'), ('debug', None))
# The groups of modes in the menu's order: the keys of battle_modes (game/battle_modes.py).
_GROUPS = ('random', 'competitive', 'training', 'fun', 'other')


class SettingModel(FieldsModel):
    """View model of a setting on or off: its key, its label, its note, whether it is on."""

    FIELDS = (('key', ''), ('label', ''), ('note', ''), ('isOn', False))


class GroupModel(FieldsModel):
    """View model of a group of modes: its key, its label, how its battles are kept (Saving)."""

    FIELDS = (('key', ''), ('label', ''), ('saving', ''))


class SavingModel(FieldsModel):
    """View model of a way of keeping the battles: its id (Saving), its label."""

    FIELDS = (('id', ''), ('label', ''))


class MenuTextsModel(FieldsModel):
    """View model of the menu's texts."""

    FIELDS = (('title', ''), ('keepBattles', ''), ('saveBattle', ''), ('deleteBattles', ''),
              ('deleteConfirm', ''), ('deleteChoice', ''), ('cancelChoice', ''),
              ('modPageBugs', ''), ('modPageLike', ''), ('openModPage', ''),
              ('modPageSite', ''))


class SettingsMenuModel(ViewModel):
    """View model of the menu: its texts (MenuTextsModel), the settings on or off (SettingModel),
    the groups of modes (GroupModel), the ways of keeping their battles (SavingModel), whether the
    selected battle can be saved and the battles deleted. The commands: onToggle({key}) of a click
    on a setting, onSaving({group, saving}) of a way chosen for a group, onSave() of the save,
    onDelete() of the delete the player said yes to, onOpenModPage() of the link."""

    def __init__(self):
        super(SettingsMenuModel, self).__init__(properties=6, commands=5)

    @property
    def texts(self):
        """The menu's texts (MenuTextsModel)."""
        return self._getViewModel(0)

    def set_settings(self, settings, groups):
        """Put the settings on or off (SettingModel) and the groups (GroupModel) in place of those
        shown."""
        with self.transaction():
            for index, models in ((1, settings), (2, groups)):
                items = self._getArray(index)
                items.clear()
                for model in models:
                    items.addViewModel(model)
                items.invalidate()

    def set_savings(self, savings):
        """Put the ways of keeping the battles (SavingModel) in place of those shown."""
        items = self._getArray(3)
        items.clear()
        for saving in savings:
            items.addViewModel(saving)
        items.invalidate()

    def set_actions(self, can_save, can_delete):
        """Tell whether the selected battle can be saved and the battles deleted."""
        with self.transaction():
            self._setBool(4, can_save)
            self._setBool(5, can_delete)

    def _initialize(self):
        super(SettingsMenuModel, self)._initialize()
        self._addViewModelProperty('texts', MenuTextsModel())
        self._addArrayProperty('items', Array())
        self._addArrayProperty('groups', Array())
        self._addArrayProperty('savings', Array())
        self._addBoolProperty('canSave', False)
        self._addBoolProperty('canDelete', False)
        self.onToggle = self._addCommand('onToggle')
        self.onSaving = self._addCommand('onSaving')
        self.onSave = self._addCommand('onSave')
        self.onDelete = self._addCommand('onDelete')
        self.onOpenModPage = self._addCommand('onOpenModPage')


def _message(message):
    # The client's message: its popup at the bottom right, then in the notification center.
    SystemMessages.pushMessage(message, type=SystemMessages.SM_TYPE.Information,
                               priority=NotificationPriorityLevel.MEDIUM)


class SettingsMenuPresenter(object):
    """Shows the settings in the menu's model, changes them and does the menu's actions.

    settings: storage.json_settings.JsonSettings. files: services.saved_battles.BattleFiles.
    on_changed(): called after a setting changed and the file was written. on_deleted(): called
    after the battles were deleted.
    """

    def __init__(self, model, settings, files, on_changed, on_deleted):
        self._model = model
        self._settings = settings
        self._files = files
        self._on_changed = on_changed
        self._on_deleted = on_deleted
        # The selected battle's arena_unique_id; None without one.
        self._battle = None

    def show(self):
        """Show the texts, the settings as they are and the actions."""
        delete_choice, cancel_choice = delete_choices()
        self._model.texts.set_fields({
            'title': settings_title(), 'keepBattles': text('keep_battles'),
            'saveBattle': text('save_battle'), 'deleteBattles': text('delete_battles'),
            'deleteConfirm': text('delete_confirm'), 'deleteChoice': delete_choice,
            'cancelChoice': cancel_choice, 'modPageBugs': text('mod_page_bugs'),
            'modPageLike': text('mod_page_like'), 'openModPage': text('open_mod_page'),
            'modPageSite': MOD_PAGE_SITE})
        savings = []
        for saving in Saving.ALL:
            model = SavingModel()
            model.set_fields({'id': saving, 'label': text('saving_' + saving)})
            savings.append(model)
        self._model.set_savings(savings)
        self._show_settings()
        self._show_actions()

    def set_battle(self, arena_unique_id):
        """The selected battle: its arena_unique_id, None without one."""
        self._battle = arena_unique_id
        self._show_actions()

    def toggle(self, args):
        """The command onToggle({key}): turn the setting over, write the file."""
        key = args['key']
        if key not in [flag for flag, _ in _FLAGS]:
            raise ValueError('not a setting of the menu: %r' % key)
        setattr(self._settings, key, not getattr(self._settings, key))
        self._changed()

    def set_saving(self, args):
        """The command onSaving({group, saving}): keep the group's battles so, write the file."""
        group, saving = args['group'], args['saving']
        if group not in _GROUPS or saving not in Saving.ALL:
            raise ValueError('not a group and a way of keeping: %r, %r' % (group, saving))
        self._settings.battle_modes[group] = saving
        self._changed()

    def save_battle(self, args=None):
        """The command onSave(): write the selected battle to its file."""
        if self._battle is None:
            raise ValueError('no battle selected')
        path = self._files.save(self._battle)
        _message(text('battle_saved') % {'name': NAME, 'path': path})

    def delete_battles(self, args=None):
        """The command onDelete(): delete all the battles, in memory and on disk."""
        if self._files.delete_all():
            _message(text('battles_deleted') % {'name': NAME})
        self._on_deleted()

    @staticmethod
    def open_mod_page(args=None):
        """The command onOpenModPage(): open the mod's page in the system browser."""
        dependency.instance(IExternalLinksController).open(MOD_PAGE_URL)

    def _changed(self):
        self._settings.save()
        self._show_settings()
        self._on_changed()

    def _show_settings(self):
        settings = []
        for key, note in _FLAGS:
            model = SettingModel()
            model.set_fields({'key': key, 'label': text(key), 'note': text(note) if note else '',
                              'isOn': getattr(self._settings, key)})
            settings.append(model)
        groups = []
        for group in _GROUPS:
            model = GroupModel()
            model.set_fields({'key': group, 'label': text('modes_' + group),
                              'saving': self._settings.battle_modes[group]})
            groups.append(model)
        self._model.set_settings(settings, groups)

    def _show_actions(self):
        self._model.set_actions(self._battle is not None, self._files.has_battles())
