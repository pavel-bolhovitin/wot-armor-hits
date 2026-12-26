// Vehicle card: a player of a hit by its role and name, the vehicle's picture over its nation's flag
// with its tier and name, beside it the icons of its modules, each with the client's tooltip. The
// shell has the mark of its mode in the corner where the client marks a gun's mechanic.
// Its styles are in VehicleCard.css.
import { element, setImage, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { tooltipOnHover } from "../../common/tooltip.js";

function picture(className, path) {
    const node = element("div", className);
    setImage(node, path);
    return node;
}

function moduleIcon(module) {
    const icon = picture("vehicleCard__module", module.icon);
    if (module.tier) {
        icon.appendChild(element("div", "vehicleCard__moduleTier", module.tier));
    }
    if (module.shellMode) {
        icon.appendChild(element("div", `vehicleCard__mode vehicleCard__mode__${module.shellMode}`));
    }
    return icon;
}

// The card of the vehicle (VehicleCardModel), the index-th one of the hit; tooltipIds: of the
// modules' tooltips (common/tooltip.js).
export function vehicleCard(vehicle, index, tooltipIds) {
    const modules = arrayItems(vehicle.modules).map((module, moduleIndex) => {
        const icon = moduleIcon(module);
        tooltipOnHover(icon, tooltipIds, { vehicle: index, module: moduleIndex });
        return icon;
    });
    return withChildren(element("div", "vehicleCard"), [
        withChildren(element("div", "vehicleCard__who"), [
            element("div", "vehicleCard__role", vehicle.role),
            element("div", "vehicleCard__player", vehicle.player),
        ]),
        withChildren(element("div", "vehicleCard__body"), [
            withChildren(element("div", "vehicleCard__vehicle"), [
                picture("vehicleCard__flag", vehicle.flag),
                picture("vehicleCard__image", vehicle.image),
                withChildren(element("div", "vehicleCard__caption"), [
                    element("div", "", vehicle.tier),
                    element("div", "vehicleCard__name", vehicle.vehicleName),
                ]),
            ]),
            withChildren(element("div", "vehicleCard__modules"), modules),
        ]),
    ]);
}
