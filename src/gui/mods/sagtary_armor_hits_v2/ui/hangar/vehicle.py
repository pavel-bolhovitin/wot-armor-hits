"""HangarVehicle: the vehicle the hangar shows while the page is open.

Shown like the client's Vehicle Hub does, as the preview vehicle (g_currentPreviewVehicle), where
the main page shows the hangar's own vehicle:

- the vehicle has its modules of the battle (its compact descriptor), as the hits are on them; a
  maps training dummy is shown as the vehicle it copies, with that one's default modules;
- no cosmetics, only the national emblems: the client's empty outfit (without an outfit the
  client puts a style locked on the vehicle);
- no marks of excellence on the gun: the client draws there the player's own marks of the
  vehicle type, whoever's the vehicle is. While a vehicle of a battle is shown, the method of
  the hangar vehicles that gives them (HangarVehicleAppearance._getThisVehicleDossierInsigniaRank)
  gives none; it is put back before the hangar's own vehicle loads again;
- no vehicle: HangarSpace.removeVehicle, as the client's vehicle preview does before it loads its
  own.

What the client does with the same vehicle type again (version 1 found it in the game): the
preview vehicle with other modules loads again only after another selection; the preview vehicle
whose model was removed does not load again by itself.
"""
from __future__ import absolute_import, division, print_function

from CurrentVehicle import g_currentPreviewVehicle, g_currentVehicle
from gui.hangar_vehicle_appearance import HangarVehicleAppearance
from helpers import dependency
from items import vehicles
from skeletons.gui.customization import ICustomizationService
from skeletons.gui.shared import IItemsCache
from skeletons.gui.shared.utils import IHangarSpace

from ..client_names import original_type_cd

# What the hangar shows besides a vehicle's descriptor: its own vehicle, no vehicle.
_OWN = 'own'
_NONE = 'none'
# The hangar vehicles' method that gives the marks of excellence on the gun.
_MARKS_ON_GUN = '_getThisVehicleDossierInsigniaRank'


class _MarksOnGun(object):
    # The marks of excellence on the guns of the hangar's vehicles: hidden, or as the client
    # shows them.

    def __init__(self):
        # While the marks are hidden: the client's method and the one put in its place.
        self._client_method = None
        self._no_marks = None

    def hide(self):
        if self._client_method is not None:
            return
        client_method = self._client_method = vars(HangarVehicleAppearance)[_MARKS_ON_GUN]

        def no_marks(appearance):
            # Left in the class under another mod's method after show: the client's method.
            if self._client_method is None:
                return client_method(appearance)
            return 0

        no_marks.__name__ = _MARKS_ON_GUN
        setattr(HangarVehicleAppearance, _MARKS_ON_GUN, no_marks)
        self._no_marks = no_marks

    def show(self):
        if self._client_method is None:
            return
        # A method another mod put over this one after hide stays: taking this one out would
        # take out the other mod's one too.
        if vars(HangarVehicleAppearance)[_MARKS_ON_GUN] is self._no_marks:
            setattr(HangarVehicleAppearance, _MARKS_ON_GUN, self._client_method)
        self._client_method = self._no_marks = None


class HangarVehicle(object):
    """Shows a vehicle of a battle in the hangar, or none, or the hangar's own vehicle again."""

    def __init__(self):
        # The compact descriptor (hex) shown, _NONE or _OWN.
        self._shown = _OWN
        # The last compact descriptor shown.
        self._last = None
        # The vehicle type (intCD) the hangar shows for the battle's vehicle shown; None for
        # the hangar's own vehicle and for none.
        self.shown_type_cd = None
        self._marks = _MarksOnGun()

    def show(self, vehicle_descriptor):
        """Show the vehicle of the compact descriptor (hex); None: no vehicle."""
        if vehicle_descriptor is None:
            if self._shown != _NONE:
                dependency.instance(IHangarSpace).removeVehicle()
                self._shown = _NONE
                self.shown_type_cd = None
        elif vehicle_descriptor != self._shown:
            self._select(vehicle_descriptor)
            self._shown = self._last = vehicle_descriptor

    def show_own(self):
        """Show the hangar's own vehicle again."""
        if self._shown == _OWN:
            return
        self._marks.show()
        if g_currentPreviewVehicle.isPresent():
            g_currentPreviewVehicle.selectNoVehicle()
        else:
            g_currentVehicle.refreshModel()
        self._shown = _OWN
        self.shown_type_cd = None

    def _select(self, vehicle_descriptor):
        compact_descr = vehicle_descriptor.decode('hex')
        type_cd = vehicles.getVehicleTypeCompactDescr(compact_descr)
        shown_cd = original_type_cd(type_cd)
        str_cd = compact_descr if shown_cd == type_cd else None
        self.shown_type_cd = shown_cd
        if str_cd is None:
            item = dependency.instance(IItemsCache).items.getItemByCD(shown_cd)
            outfit_cd = item.descriptor.makeCompactDescr()
        else:
            outfit_cd = str_cd
        outfit = dependency.instance(ICustomizationService).getEmptyOutfitWithNationalEmblems(
            vehicleCD=outfit_cd)
        self._marks.hide()
        if g_currentPreviewVehicle.intCD == shown_cd:
            if self._shown == _NONE and self._last == vehicle_descriptor:
                dependency.instance(IHangarSpace).updatePreviewVehicle(
                    g_currentPreviewVehicle.item, outfit, showWaitingBg=False)
                return
            g_currentPreviewVehicle.selectNoVehicle()
        g_currentPreviewVehicle.selectVehicle(shown_cd, vehicleStrCD=str_cd, outfit=outfit,
                                              showWaitingBg=False)
