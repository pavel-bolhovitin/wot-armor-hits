// Damaged devices: the modules and the crew after a hit, as the battle's damage panel: two columns
// of module kinds with the vehicle from above between them, the crew in a row under a line. An
// icon's color tells the state; what the hit damaged is framed, the rest is dim.
// Its styles are in DamagedDevices.css.
import { element, setImage, withChildren } from "../../common/dom.js";

// In rem: the top of the front wheels, how far below them the rear ones are.
const WHEEL_TOP = 32;
const WHEEL_WAY = 98;

function cells(devices, group, className) {
    return withChildren(
        element("div", className),
        devices
            .filter((device) => device.group === group)
            .map((device) => {
                const icon = element("div", "damagedDevices__icon");
                setImage(icon, device.icon);
                return withChildren(element("div", `damagedDevices__cell damagedDevices__cell__${device.state}`), [icon]);
            })
    );
}

// The vehicle from above, its gun forward: the tracks or the wheels, the hull, the gun, the turret.
function tank(parts) {
    const part = (name, state) =>
        element("div", `damagedDevices__part damagedDevices__part__${name} damagedDevices__part__${state}`);
    const running = parts.map(({ name, row, rowCount, state }) => {
        const node = part(name, state);
        if (rowCount > 1) {
            node.style.top = `${WHEEL_TOP + (WHEEL_WAY * row) / (rowCount - 1)}rem`;
        }
        return node;
    });
    const body = ["hull", "gun", "turret"].map((name) => part(name, "normal"));
    return withChildren(element("div", "damagedDevices__tank"), running.concat(body));
}

// The modules and the crew (DeviceModel) and the vehicle's tracks or wheels (TankPartModel).
export function damagedDevices(devices, tankParts) {
    return withChildren(element("div", "damagedDevices"), [
        withChildren(element("div", "damagedDevices__vehicle"), [
            cells(devices, "left", "damagedDevices__column"),
            tank(tankParts),
            cells(devices, "right", "damagedDevices__column"),
        ]),
        cells(devices, "crew", "damagedDevices__crew"),
    ]);
}
