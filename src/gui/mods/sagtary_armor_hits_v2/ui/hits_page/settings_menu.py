"""The settings menu right of the battle selector: the settings the page changes, each on or off;
a click turns one over and writes the settings file. The labels are the mod's texts (ui/texts.py),
the title the client's. Its script and style: components/SettingsButton/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ..client_names import settings_title
from ..texts import text
from .fields_model import FieldsModel

# The settings of the menu, in its order: the names of the settings' fields and of their texts.
_KEYS = ('show_friendly_fire',)


class SettingModel(FieldsModel):
    """View model of a setting: its key, its label, whether it is on."""

    FIELDS = (('key', ''), ('label', ''), ('isOn', False))


class SettingsMenuModel(ViewModel):
    """View model of the menu: its title, the settings (SettingModel); the command
    onToggle({key}) of a click on a setting."""

    def __init__(self):
        super(SettingsMenuModel, self).__init__(properties=2, commands=1)

    def set_menu(self, title, settings):
        """Put the title and the settings (SettingModel) in place of those shown."""
        with self.transaction():
            self._setString(0, title)
            items = self._getArray(1)
            items.clear()
            for setting in settings:
                items.addViewModel(setting)
            items.invalidate()

    def _initialize(self):
        super(SettingsMenuModel, self)._initialize()
        self._addStringProperty('title', '')
        self._addArrayProperty('items', Array())
        self.onToggle = self._addCommand('onToggle')


class SettingsMenuPresenter(object):
    """Shows the settings in the menu's model and turns one over on a click.

    settings: storage.json_settings.JsonSettings. on_changed(): called after a setting changed and
    the file was written.
    """

    def __init__(self, model, settings, on_changed):
        self._model = model
        self._settings = settings
        self._on_changed = on_changed

    def show(self):
        """Show the settings as they are."""
        items = []
        for key in _KEYS:
            item = SettingModel()
            item.set_fields({'key': key, 'label': text(key),
                             'isOn': getattr(self._settings, key)})
            items.append(item)
        self._model.set_menu(settings_title(), items)

    def toggle(self, args):
        """The command onToggle({key}): turn the setting over, write the file."""
        key = args['key']
        if key not in _KEYS:
            raise ValueError('not a setting of the menu: %r' % key)
        setattr(self._settings, key, not getattr(self._settings, key))
        self._settings.save()
        self.show()
        self._on_changed()
