"""The minimap at the bottom of the hits panel: the map of the selected battle and where the
vehicles were at the chosen hit, with the line of its shot.

The picture is the client's map seen from above (ui/client_names.minimap_image); hidden for a map
the client has none of (some maps of events). The vehicles, their places and their order are
queries/minimap.py's. They look as on the battle's minimap: the icons of the client's battle atlas
(ui/battle_atlas.py), the recorder's arrow turned to its hull's heading, the others by their class
and side; a vehicle of an unknown class has no icon, the page shows a plain mark. Next to each
but the recorder's is the vehicle's short name, as the client's minimap has it. The page draws
the corners of the guns' headings under all the names, the names under all the icons, in the same
order; the shot's line is over the corners. Its script and style:
components/Minimap/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import Array, ViewModel

from ...queries.minimap import ALLY, ENEMY, RECORDER, SQUADMAN, Minimap, hit_minimap
from ..client_names import (map_bounding_box, minimap_image, minimap_title, vehicle_class,
                            vehicle_name)
from .fields_model import FieldsModel

_RECORDER_ICON = 'PersonalArrowEntry'
# The point of the arrow that is on the vehicle's place, from the icon's top left, in the atlas's
# pixels (measured in the client 2.4.1.1).
_RECORDER_ANCHOR = (94.5, 201.5)
# The other icons' is their middle, moved to the middle of what is drawn: it is that much to the
# left in all of them (measured in the client 2.4.2.2).
_ICON_SHIFT = 0.5
# The icon of a class by the side: the client's colors without the color blind mode.
_ICONS = {SQUADMAN: '%s_squadman_gold', ENEMY: '%s_enemy_red', ALLY: '%s_ally_green'}


class MinimapVehicleModel(FieldsModel):
    """View model of a vehicle on the map.

    x, y: its place, 0 to 1 of the map's side from the top left. side: queries.minimap's. name:
    '' for the recorder's vehicle and when the type is not known. iconX, iconY, iconWidth,
    iconHeight: its icon in the atlas, in the atlas's pixels; width 0 without an icon. anchorX,
    anchorY: the icon's point on the vehicle's place. rotation: radians the icon is turned
    clockwise. gunYaw: radians of the gun's heading clockwise from up, with hasGunYaw. healthPart:
    the health, 0 to 1 of the largest, with hasHealth: False when not known.
    """

    FIELDS = (('x', 0.0), ('y', 0.0), ('side', ''), ('name', ''), ('iconX', 0), ('iconY', 0),
              ('iconWidth', 0), ('iconHeight', 0), ('anchorX', 0.0), ('anchorY', 0.0),
              ('rotation', 0.0), ('hasGunYaw', False), ('gunYaw', 0.0), ('hasHealth', False),
              ('healthPart', 0.0))


class ShotLineModel(FieldsModel):
    """View model of the shot's line. side: queries.hit_rows.SIDES of the hit, '' without a line.
    startX, startY, endX, endY: its ends, 0 to 1 of the map's side from the top left. isRay: only
    the vehicle at the start is known."""

    FIELDS = (('side', ''), ('startX', 0.0), ('startY', 0.0), ('endX', 0.0), ('endY', 0.0),
              ('isRay', False))


class MinimapModel(ViewModel):
    """View model of the minimap: its title; the map's picture, '' hides the minimap; the battle
    atlas; the vehicles (MinimapVehicleModel), the lowest one first; the shot's line
    (ShotLineModel); the key of the hit, another one for each hit, '' without one: the page tells
    by it a new hit from the same one shown again."""

    def __init__(self):
        super(MinimapModel, self).__init__(properties=6)

    def set_minimap(self, title, image, atlas, vehicles, line, hit_key):
        """Put the minimap's values in place of those shown; line: the fields of ShotLineModel,
        none of them without a line."""
        with self.transaction():
            self._setString(0, title)
            self._setString(1, image)
            self._setString(2, atlas)
            items = self._getArray(3)
            items.clear()
            for vehicle in vehicles:
                items.addViewModel(vehicle)
            items.invalidate()
            self._getViewModel(4).set_fields(dict(ShotLineModel.FIELDS, **line))
            self._setString(5, hit_key)

    def _initialize(self):
        super(MinimapModel, self)._initialize()
        self._addStringProperty('title', '')
        self._addStringProperty('image', '')
        self._addStringProperty('atlas', '')
        self._addArrayProperty('vehicles', Array())
        self._addViewModelProperty('shotLine', ShotLineModel())
        self._addStringProperty('hitKey', '')


class MinimapPresenter(object):
    """Shows the chosen hit's vehicles on the map of its battle. atlas: ui.battle_atlas's."""

    def __init__(self, model, atlas):
        self._model = model
        self._atlas = atlas

    def show(self, battle, row):
        """Show the map of the battle (models.battle.Battle) with the vehicles and the shot of its
        hit (queries.hit_rows.HitRow); the map only without a hit (None), None for the battle
        hides the minimap."""
        image, minimap, hit_key = '', Minimap((), None), ''
        if battle is not None:
            image = minimap_image(battle.arena_type_id)
        if image and row is not None:
            minimap = hit_minimap(battle, row.hit_index, row.hit_dir_yaw,
                                  map_bounding_box(battle.arena_type_id), vehicle_class)
            hit_key = '%s:%s' % (battle.arena_unique_id, row.hit_index)
        line = minimap.shot_line
        self._model.set_minimap(
            title=minimap_title(), image=image, atlas=self._atlas.image,
            vehicles=[self._vehicle_model(vehicle) for vehicle in minimap.vehicles],
            hit_key=hit_key,
            line={} if line is None else {
                'side': row.side, 'startX': line.start[0], 'startY': line.start[1],
                'endX': line.end[0], 'endY': line.end[1], 'isRay': line.is_ray})

    def _vehicle_model(self, vehicle):
        fields = {'x': vehicle.x, 'y': vehicle.y, 'side': vehicle.side}
        if vehicle.side != RECORDER and vehicle.vehicle_type_cd is not None:
            fields['name'] = vehicle_name(vehicle.vehicle_type_cd)
        if vehicle.health_part is not None:
            fields.update(hasHealth=True, healthPart=vehicle.health_part)
        if vehicle.gun_yaw is not None:
            fields.update(hasGunYaw=True, gunYaw=vehicle.gun_yaw)
        if vehicle.side == RECORDER:
            icon, anchor = self._atlas.icon(_RECORDER_ICON), _RECORDER_ANCHOR
            fields['rotation'] = vehicle.hull_yaw or 0.0
        elif vehicle.class_tag is not None:
            icon = self._atlas.icon(_ICONS[vehicle.side] % vehicle.class_tag)
            anchor = (icon.width / 2 - _ICON_SHIFT, icon.height / 2)
        else:
            icon = None
        if icon is not None:
            fields.update(iconX=icon.x, iconY=icon.y, iconWidth=icon.width,
                          iconHeight=icon.height, anchorX=anchor[0], anchorY=anchor[1])
        model = MinimapVehicleModel()
        model.set_fields(fields)
        return model
