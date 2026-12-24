"""HangarShot: the chosen hit on the hangar's vehicle while the page is open.

The vehicle turns its turret and gun as the target had them at the hit (the client's armor page
turns them so: the turret rotator, the gun's angle), at once; without them known, as the hangar
has them. A turret or a gun that does not turn stays. Then the hit's way is drawn on it
(hit_way.py), again on every frame by the parts' nodes as they are then: the nodes take the
turn on a later frame, and the way follows them.

The view: the camera flies round the way's first point (or the burst) when the hit is chosen and
when that point moves (the turret turned under it); back round the vehicle for a hit without a
way. In the shooter view it looks along the shell, from behind it, _DISTANCE meters away; else
from the same side, turned _TURN radians to the side and _RISE up, so the way is seen. The
shooter view shows the sight at the way's start instead of the shell's model, also when the mouse
turns the camera: only the toggle changes them. A burst near the vehicle has no shooter view, as
where the shell came from is not known: with the toggle on it is shown as with it off. The reset
flies the camera to the view again; without a way, back round the vehicle.

It draws when the hangar shows the hit's vehicle, loaded: at once, or when the hangar tells it
loaded it (onVehicleChanged); the way goes when the hangar starts to change the vehicle
(onVehicleChangeStarted). The armor's normal at a last ricochet comes from the vehicle's
collision model, a few frames after the vehicle: it is looked for on each frame, up to
_NORMAL_FRAMES frames; without it the way out of the ricochet is not drawn.

The armor the shell met (hit_armor.py) needs the collision model too, and the turret as it is on
the way: it is looked for on each frame the first point stays, up to _ARMOR_FRAMES frames, and the
follower is told when it is found.
"""
from __future__ import absolute_import, division, print_function

from helpers import dependency
from skeletons.gui.shared.utils import IHangarSpace

from ...game.error_boundary import error_boundary
from .hit_armor import hit_armor
from .hit_way import (armor_normal, burst_on_vehicle, has_way, hit_way, is_ricochet_out,
                      put_way)
from .shapes import SceneShapes

# The view: the camera's distance to the point in meters; the hit's view turned to the side and
# up from the shooter's, in radians.
_DISTANCE = 6.0
_TURN = 0.6
_RISE = 0.35
# Meters the first point may move and stay where it was.
_SAME_PLACE = 1e-3
# The frames to look for the armor's normal at a last ricochet.
_NORMAL_FRAMES = 60
# The frames to look for the armor the shell met.
_ARMOR_FRAMES = 300


class HangarShot(object):
    """Shows the chosen hit on the hangar's vehicle; camera: HangarCamera, overlay: HangarArmor
    with the hit's shell."""

    def __init__(self, camera, overlay):
        self._camera = camera
        self._overlay = overlay
        self._shapes = SceneShapes()
        self.is_shooter_view = False
        # (queries.hit_scene.HitScene, shell kind, the vehicle type it is on) of the chosen hit;
        # None without one.
        self._hit = None
        # Where the shell burst on the vehicle (hit_way.burst_on_vehicle), None without it.
        self._burst_point = None
        # The armor's normal at a last ricochet, and the frames it was looked for.
        self._normal = None
        self._normal_frames = 0
        # The armor the shell met (hit_armor.HitArmor), None until it is found, the frames it was
        # looked for and who is told when it is found.
        self.armor = None
        self._armor_frames = 0
        self._on_armor = None
        # The first point and the direction (hit_way.Way.first) the camera last flew to.
        self._first = None
        self._on_change_started = error_boundary('HangarShot: take the way off', self._take_off)
        self._on_changed = error_boundary('HangarShot: draw the way', self._draw)

    def open(self):
        """Follow the hangar's vehicle."""
        hangar_space = dependency.instance(IHangarSpace)
        hangar_space.onVehicleChangeStarted += self._on_change_started
        hangar_space.onVehicleChanged += self._on_changed

    def close(self):
        """Take the way off and forget the hit."""
        hangar_space = dependency.instance(IHangarSpace)
        hangar_space.onVehicleChanged -= self._on_changed
        hangar_space.onVehicleChangeStarted -= self._on_change_started
        self._shapes.clear()
        self._hit = None
        self._first = None
        self.armor = None
        self._on_armor = None

    def follow_armor(self, on_armor):
        """Call on_armor() when the armor of a hit is found, until close()."""
        self._on_armor = on_armor

    def show(self, scene, kind, type_cd):
        """Show the hit (queries.hit_scene.HitScene) of the shell kind (a name of
        SHELL_TYPES_LIST, None when not known) on the vehicle of the type (intCD) the hangar
        shows; scene None: no hit."""
        hit = None if scene is None else (scene, kind, type_cd)
        if hit == self._hit:
            return
        self._hit = hit
        self._burst_point = None
        if scene is not None and scene.burst is not None:
            self._burst_point = burst_on_vehicle(scene.burst)
        self._normal = None
        self._normal_frames = 0
        self.armor = None
        self._armor_frames = 0
        self._first = None
        self._shapes.clear()
        if hit is None or not has_way(scene, kind):
            self._camera.fly_back()
        if hit is not None:
            self._draw()

    def set_shooter_view(self, is_on):
        """Turn the shooter view on or off; the camera flies to the view."""
        self.is_shooter_view = is_on
        self.reset_camera()

    def reset_camera(self):
        """Fly the camera to the hit's view; without a way, back round the vehicle."""
        if self._first is None:
            self._camera.fly_back()
        else:
            self._fly(*self._first)

    def _take_off(self, *args):
        self._shapes.clear()

    def _draw(self, *args):
        entity = self._entity()
        if entity is None:
            return
        scene = self._hit[0]
        _set_pose(entity, scene.turret_yaw, scene.gun_pitch)
        self._shapes.follow(self._build)

    def _entity(self):
        # The hangar's vehicle entity when it is the hit's vehicle and has loaded; else None.
        hangar_space = dependency.instance(IHangarSpace)
        if self._hit is None or not hangar_space.isModelLoaded:
            return None
        entity = hangar_space.getVehicleEntity()
        if entity is None or not entity.isVehicleLoaded:
            return None
        if entity.typeDescriptor.type.compactDescr != self._hit[2]:
            return None
        return entity

    def _build(self, shapes):
        # The way on the vehicle's nodes as they are now, into the shapes; the camera flies to
        # the first point when it moved.
        scene, kind, _ = self._hit
        entity = dependency.instance(IHangarSpace).getVehicleEntity()
        appearance = entity.appearance
        if (self._normal is None and self._normal_frames < _NORMAL_FRAMES
                and is_ricochet_out(scene, kind)):
            self._normal_frames += 1
            self._normal = armor_normal(appearance.collisions, scene, kind)
        way = hit_way(scene, kind, appearance.compoundModel, self._normal, self._burst_point,
                      dependency.instance(IHangarSpace).spaceID)
        put_way(shapes, way, kind, scene.caliber, self._looks_along())
        if way.first is not None and _moved(self._first, way.first):
            self._first = way.first
            self._fly(*way.first)
        elif (way.lead is not None and self.armor is None
              and self._armor_frames < _ARMOR_FRAMES):
            self._armor_frames += 1
            self.armor = hit_armor(entity, way.first[0], way.first[1],
                                   self._overlay.shell_params)
            if self.armor is not None and self._on_armor is not None:
                self._on_armor()

    def _looks_along(self):
        # The shooter view of the hit shown: on, and not a burst.
        return self.is_shooter_view and self._burst_point is None

    def _fly(self, point, direction):
        yaw, pitch = direction.yaw, -direction.pitch
        if not self._looks_along():
            yaw, pitch = yaw + _TURN, pitch - _RISE
        self._camera.fly_to(point, yaw, pitch, _DISTANCE)


def _moved(old, new):
    # Whether the first point (point, direction) is not where it was.
    if old is None:
        return True
    return (old[0] - new[0]).length > _SAME_PLACE or (old[1] - new[1]).length > _SAME_PLACE


def _set_pose(entity, turret_yaw, gun_pitch):
    # The turret and the gun as the target had them; as the hangar has them when not known.
    appearance = entity.appearance
    gun = entity.typeDescriptor.gun
    if turret_yaw is None or gun_pitch is None:
        appearance.rotateTurretForAnchor(None, 0.0)
        appearance.rotateGunToDefault()
        return
    if gun.staticTurretYaw is None:
        appearance.turretRotator.start(turret_yaw, 0.0)
    if gun.staticPitch is None:
        appearance.rotateGunForAngle(gun_pitch)
