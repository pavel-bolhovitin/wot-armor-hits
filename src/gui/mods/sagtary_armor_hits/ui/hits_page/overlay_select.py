"""The overlay select at the bottom of the page: the armor overlay on the hangar's vehicle, as the
client's armor page chooses it. Its title and its types are the client's texts of the armor page,
one type chosen; a click on a type shows it in the hangar (scene.py). The chosen type is a setting
(armor_overlay), written to the settings file at each choice, not in the settings menu. Its script
and style: components/OverlaySelect/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ...services.interfaces import Overlay
from ..client_names import overlay_name, overlay_title
from .fields_model import FieldsModel


class OverlayModel(FieldsModel):
    """View model of an overlay type: its id, its name."""

    FIELDS = (('id', ''), ('label', ''))


class OverlaySelectModel(ViewModel):
    """View model of the select: the title of its list, the overlay types (OverlayModel), the
    chosen one's id; the command onSelect({id}) of a click on a type."""

    def __init__(self):
        super(OverlaySelectModel, self).__init__(properties=3, commands=1)

    def set_select(self, title, overlays, selected_id):
        """Put the title, the types (OverlayModel) and the chosen one in place of those shown."""
        with self.transaction():
            self._setString(0, title)
            items = self._getArray(1)
            items.clear()
            for overlay in overlays:
                items.addViewModel(overlay)
            items.invalidate()
            self._setString(2, selected_id)

    def set_selected(self, selected_id):
        """Mark the type of the id chosen."""
        self._setString(2, selected_id)

    def _initialize(self):
        super(OverlaySelectModel, self)._initialize()
        self._addStringProperty('title', '')
        self._addArrayProperty('items', Array())
        self._addStringProperty('selectedId', '')
        self.onSelect = self._addCommand('onSelect')


class OverlaySelectPresenter(object):
    """Shows the overlay types in the select's model and the chosen one in the hangar.

    settings: storage.json_settings.JsonSettings, the chosen type's. on_selected(overlay): called
    with the chosen type (services.interfaces.Overlay) when the select is shown and when another
    one is chosen.
    """

    def __init__(self, model, settings, on_selected):
        self._model = model
        self._settings = settings
        self._on_selected = on_selected

    def show(self):
        """Show the types, the chosen one in the hangar too."""
        items = []
        for overlay in Overlay.ALL:
            item = OverlayModel()
            item.set_fields({'id': overlay, 'label': overlay_name(overlay)})
            items.append(item)
        selected = self._settings.armor_overlay
        self._model.set_select(overlay_title(), items, selected)
        self._on_selected(selected)

    def select(self, args):
        """The command onSelect({id}): choose the type, write the settings file."""
        overlay = args['id']
        if overlay not in Overlay.ALL:
            raise ValueError('not an overlay type: %r' % overlay)
        if overlay == self._settings.armor_overlay:
            return
        self._settings.armor_overlay = overlay
        self._settings.save()
        self._model.set_selected(overlay)
        self._on_selected(overlay)
