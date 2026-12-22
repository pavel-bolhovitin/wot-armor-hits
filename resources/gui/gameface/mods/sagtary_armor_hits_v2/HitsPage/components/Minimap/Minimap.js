// Minimap at the bottom of the hits panel (window.model.minimap): the selected battle's map seen
// from above under a header that folds it away and back, for this opening of the page only;
// hidden without a picture of the map. On the map the vehicles at the chosen hit, as on the
// battle's minimap: the icons cut out of the client's battle atlas, the recorder's arrow turned to
// its hull's heading, a plain square for a vehicle of an unknown class; next to each but the
// recorder's its name. The layers from the lowest one: the corners of the guns' headings, the line
// of the shot between the attacker and the target, the names, the icons; in each the vehicles in
// the model's order, the lowest one first.
// The map is a square as large as the room under the header; the marks are placed in parts of its
// side, their size follows it as on the battle's minimap (iconScale).
// Its styles are in Minimap.css.
import { element, setImage, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";

const RECORDER = "recorder";
// The battle's minimap (MinimapSizeConst): its sizes in pixels and the scale of the vehicles'
// icons at each (ENTRY_SCALES), within its entries, which scale with the map from its own size,
// MAP_BASE pixels (worked out from a screenshot of the largest minimap). The recorder's arrow
// scales with the map only.
const BATTLE_SIZES = [210, 260, 310, 390, 490, 610];
const ENTRY_SCALES = [1, 0.9038461538461539, 0.8387096774193548, 0.7692307692307692,
    0.7142857142857142, 0.6721311475409837];
const MAP_BASE = 1000;
// The page's own factor of the icons' size over the battle's, for its smaller map.
const ICON_FACTOR = 1.5;
// The gun's corner: its picture's size in pixels, the apex in the middle of its bottom.
const CORNER_WIDTH = 60;
const CORNER_HEIGHT = 70;
// The name: how far it is from the vehicle's place, in atlas pixels as the icons; the width of its
// letter, about, in rem, to tell whether it fits the map.
const NAME_OFFSET = 20;
const NAME_LETTER_REM = 6;

// The scale of the vehicles' icons on the battle's minimap of the size, between its sizes in a
// straight line.
function entryScale(size) {
    for (let index = 1; index < BATTLE_SIZES.length; index++) {
        if (size <= BATTLE_SIZES[index]) {
            const start = BATTLE_SIZES[index - 1];
            const part = (size - start) / (BATTLE_SIZES[index] - start);
            return ENTRY_SCALES[index - 1] + part * (ENTRY_SCALES[index] - ENTRY_SCALES[index - 1]);
        }
    }
    return ENTRY_SCALES[ENTRY_SCALES.length - 1];
}

// The scale of an icon, atlas pixels to screen pixels, on the map of the side; not below the
// battle's smallest one.
function iconScale(side, isRecorder) {
    const size = Math.max(side, BATTLE_SIZES[0]);
    return (ICON_FACTOR * size * (isRecorder ? 1 : entryScale(size))) / MAP_BASE;
}

// A node of the size with its point (anchorX, anchorY) on the vehicle's place, scaled and turned
// about it.
function mark(className, vehicle, { width, height, anchorX, anchorY, scale, radians }) {
    const node = element("div", `minimap__mark ${className}`);
    const style = node.style;
    style.left = `${100 * vehicle.x}%`;
    style.top = `${100 * vehicle.y}%`;
    style.width = `${width}px`;
    style.height = `${height}px`;
    style.marginLeft = `${-anchorX}px`;
    style.marginTop = `${-anchorY}px`;
    style.transformOrigin = `${anchorX}px ${anchorY}px`;
    style.transform = `scale(${scale}) rotate(${(radians * 180) / Math.PI}deg)`;
    return node;
}

function gunCorner(vehicle, side) {
    return mark(`minimap__corner__${vehicle.side}`, vehicle, {
        width: CORNER_WIDTH,
        height: CORNER_HEIGHT,
        anchorX: CORNER_WIDTH / 2,
        anchorY: CORNER_HEIGHT,
        scale: iconScale(side, false),
        radians: vehicle.gunYaw,
    });
}

// The line of the shot in the color of the hit's side; a ray, with only the vehicle at its start
// known, fades out to its end.
function shotLine(line, side) {
    const x = (line.endX - line.startX) * side;
    const y = (line.endY - line.startY) * side;
    const node = element("div", `minimap__line minimap__line__${line.side}`);
    node.classList.toggle("minimap__line__ray", Boolean(line.isRay));
    node.style.left = `${100 * line.startX}%`;
    node.style.top = `${100 * line.startY}%`;
    node.style.width = `${Math.sqrt(x * x + y * y)}px`;
    node.style.transform = `rotate(${(Math.atan2(y, x) * 180) / Math.PI}deg)`;
    return node;
}

function vehicleMark(vehicle, side, atlas) {
    if (!vehicle.iconWidth) {
        const plain = element("div", `minimap__plain minimap__plain__${vehicle.side}`);
        plain.style.left = `${100 * vehicle.x}%`;
        plain.style.top = `${100 * vehicle.y}%`;
        return plain;
    }
    const icon = mark("minimap__icon", vehicle, {
        width: vehicle.iconWidth,
        height: vehicle.iconHeight,
        anchorX: vehicle.anchorX,
        anchorY: vehicle.anchorY,
        scale: iconScale(side, vehicle.side === RECORDER),
        radians: vehicle.rotation,
    });
    setImage(icon, atlas);
    icon.style.backgroundPosition = `${-vehicle.iconX}px ${-vehicle.iconY}px`;
    return icon;
}

// The vehicle's name at the right of its icon, at the left when the map ends before it does.
function vehicleName(vehicle, side) {
    const name = element("div", `minimap__name minimap__name__${vehicle.side}`, vehicle.name);
    const offset = NAME_OFFSET * iconScale(side, false);
    const place = vehicle.x * side;
    const width = viewEnv.remToPx(NAME_LETTER_REM * vehicle.name.length);
    if (place + offset + width > side) {
        name.style.right = `${side - place + offset}px`;
    } else {
        name.style.left = `${place + offset}px`;
    }
    name.style.top = `${100 * vehicle.y}%`;
    return name;
}

// Makes the minimap at the end of parent, the hits panel, once; gives the paths of the model it
// reads and its drawing.
export function mountMinimap(parent) {
    const title = element("div", "minimap__title");
    const header = withChildren(element("div", "minimap__header"), [
        title,
        element("div", "minimap__arrow"),
    ]);
    const square = element("div", "minimap__square");
    const room = withChildren(element("div", "minimap__room"), [square]);
    const root = withChildren(element("div", "minimap"), [header, room]);
    parent.appendChild(root);
    // The map's side in pixels.
    let side = 0;

    function draw(model) {
        title.textContent = model.title;
        root.classList.toggle("minimap__visible", Boolean(model.image));
        setImage(square, model.image);
        square.textContent = "";
        const vehicles = arrayItems(model.vehicles);
        vehicles
            .filter((vehicle) => vehicle.hasGunYaw)
            .forEach((vehicle) => square.appendChild(gunCorner(vehicle, side)));
        if (model.shotLine.side) {
            square.appendChild(shotLine(model.shotLine, side));
        }
        vehicles
            .filter((vehicle) => vehicle.name)
            .forEach((vehicle) => square.appendChild(vehicleName(vehicle, side)));
        vehicles.forEach((vehicle) => square.appendChild(vehicleMark(vehicle, side, model.atlas)));
    }

    header.addEventListener("click", () => root.classList.toggle("minimap__folded"));
    new ResizeObserver(() => {
        side = Math.min(room.clientWidth, room.clientHeight);
        square.style.width = `${side}px`;
        square.style.height = `${side}px`;
        if (window.model) {
            draw(window.model.minimap);
        }
    }).observe(room);

    return {
        paths: ["minimap", "minimap.vehicles", "minimap.shotLine"],
        draw: (model) => draw(model.minimap),
    };
}
