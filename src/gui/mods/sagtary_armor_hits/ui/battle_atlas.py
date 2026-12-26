"""BattleAtlas: the client's battle atlas, the picture with the icons of the battle's minimap."""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

import ResMgr

_TEXTURE = 'gui/flash/atlases/battleAtlas.dds'
_ITEMS = 'gui/flash/atlases/battleAtlas.xml'

AtlasIcon = namedtuple('AtlasIcon', ('x', 'y', 'width', 'height'))


class BattleAtlas(object):
    """The places of the icons in the atlas, in its pixels; read once, on the first use."""

    image = 'img://' + _TEXTURE

    def __init__(self):
        self._icons = None

    def icon(self, name):
        """Return the place of the icon (AtlasIcon); an unknown name is an error."""
        if self._icons is None:
            self._icons = {
                item.readString('name').strip(): AtlasIcon(
                    item.readInt('x'), item.readInt('y'), item.readInt('width'),
                    item.readInt('height'))
                for item in ResMgr.openSection(_ITEMS).values()}
            ResMgr.purge(_ITEMS, True)
        return self._icons[name]
