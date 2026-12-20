"""The overlay select at the bottom of the page: the armor overlay on the hangar's vehicle, as the
client's armor page chooses it. Its title and its types are the client's texts of the armor page,
one type chosen, the penetration chance when the page opens; a click on a type shows it in the
hangar (scene.py). Its script and style: components/OverlaySelect/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ..client_names import overlay_name, overlay_title
from ..hangar.armor import OVERLAYS, PENETRATION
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

    on_selected(overlay): called with the chosen type (one of ui.hangar.armor.OVERLAYS) when the
    select is shown and when another one is chosen.
    """

    def __init__(self, model, on_selected):
        self._model = model
        self._on_selected = on_selected
        self._selected = PENETRATION

    def show(self):
        """Show the types, the chosen one in the hangar too."""
        items = []
        for overlay in OVERLAYS:
            item = OverlayModel()
            item.set_fields({'id': overlay, 'label': overlay_name(overlay)})
            items.append(item)
        self._model.set_select(overlay_title(), items, self._selected)
        self._on_selected(self._selected)

    def select(self, args):
        """The command onSelect({id}): choose the type."""
        overlay = args['id']
        if overlay not in OVERLAYS:
            raise ValueError('not an overlay type: %r' % overlay)
        if overlay == self._selected:
            return
        self._selected = overlay
        self._model.set_selected(overlay)
        self._on_selected(overlay)
