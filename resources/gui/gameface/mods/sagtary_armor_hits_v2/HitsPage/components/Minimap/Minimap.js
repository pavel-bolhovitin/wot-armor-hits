// Minimap at the bottom of the hits panel (window.model.minimap): the selected battle's map seen
// from above under a header that folds it away and back, for this opening of the page only;
// hidden without a picture of the map. On the map the vehicles at the chosen hit, as on the
// battle's minimap: the icons cut out of the client's battle atlas, the recorder's arrow turned to
// its hull's heading, a plain square for a vehicle of an unknown class; round each a ring of its
// health, when there is any, next to each but the recorder's its name. The layers from the lowest
// one: the corners of the guns' headings, the line of the shot between the attacker and the
// target, the names, the icons with their rings; in each the vehicles in the model's order, the
// lowest one first.
// The map is seen through a square view as large as the room under the header: the whole of it at
// x1, a part of it at x2 and x4 (the buttons in the header), which the mouse drags; another zoom
// and another hit put the recorder in the middle, as far as the map's edges let it. The marks are
// placed in parts of the map's side; their size follows the view's side as on the battle's minimap
// (iconScale), the same at every zoom. The zoom stays for this opening of the page.
// Its styles are in Minimap.css.
import { element, setImage, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { toggleGroup } from "../ToggleGroup/ToggleGroup.js";

const RECORDER = "recorder";
// How many times the map is larger than its view; the first one shows the whole map.
const ZOOMS = [1, 2, 4];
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
// The gun's corner: its picture's size in atlas pixels, the apex in the middle of its bottom, on the
// vehicle's place; the one of a vehicle with a ring is drawn from the ring's edge on.
const CORNER = { width: 60, height: 70 };
const RING_CORNER = { width: 64, height: 76 };
// The ring of the health: the size of its pictures in atlas pixels as the icons; the ring itself is
// 13/16 of it, the rest is the shadow.
const RING_SIZE = 72;
// The name: how far it is from the vehicle's place, in atlas pixels, past the ring; the width of its
// letter, about, in rem, to tell whether it fits the map.
const NAME_OFFSET = 34;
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

// The scale of an icon, atlas pixels to screen pixels, in the view of the side; not below the
// battle's smallest one.
function iconScale(viewSide, isRecorder) {
    const size = Math.max(viewSide, BATTLE_SIZES[0]);
    return (ICON_FACTOR * size * (isRecorder ? 1 : entryScale(size))) / MAP_BASE;
}

// Puts the node on the vehicle's place in whole pixels: the page rounds each node's place on its
// own, so the icon and its ring would come apart by a pixel.
function putAt(node, vehicle, mapSide) {
    node.style.left = `${Math.round(vehicle.x * mapSide)}px`;
    node.style.top = `${Math.round(vehicle.y * mapSide)}px`;
}

// A node of the size with its point (anchorX, anchorY) on the vehicle's place, scaled and turned
// about it; the transform moves it there, as it does not round to pixels.
function mark(className, vehicle, mapSide, { width, height, anchorX, anchorY, scale, radians }) {
    const node = element("div", `minimap__mark ${className}`);
    putAt(node, vehicle, mapSide);
    node.style.width = `${width}px`;
    node.style.height = `${height}px`;
    const turn = `rotate(${(radians * 180) / Math.PI}deg)`;
    node.style.transform = `${turn} scale(${scale}) translate(${-anchorX}px, ${-anchorY}px)`;
    return node;
}

function gunCorner(vehicle, viewSide, mapSide) {
    const { width, height } = vehicle.hasHealth ? RING_CORNER : CORNER;
    const corner = mark(`minimap__corner minimap__corner__${vehicle.side}`, vehicle, mapSide, {
        width,
        height,
        anchorX: width / 2,
        anchorY: height,
        scale: iconScale(viewSide, false),
        radians: vehicle.gunYaw,
    });
    corner.classList.toggle("minimap__corner__ring", Boolean(vehicle.hasHealth));
    return corner;
}

// The line of the shot in the color of the hit's side; a ray, with only the vehicle at its start
// known, fades out to its end.
function shotLine(line, mapSide) {
    const x = (line.endX - line.startX) * mapSide;
    const y = (line.endY - line.startY) * mapSide;
    const node = element("div", `minimap__line minimap__line__${line.side}`);
    node.classList.toggle("minimap__line__ray", Boolean(line.isRay));
    node.style.left = `${100 * line.startX}%`;
    node.style.top = `${100 * line.startY}%`;
    node.style.width = `${Math.sqrt(x * x + y * y)}px`;
    node.style.transform = `rotate(${(Math.atan2(y, x) * 180) / Math.PI}deg)`;
    return node;
}

// The ring round the vehicle's icon: from the top clockwise the health left on a dark track,
// the track alone when none is left.
// An even number of pixels, so that its middle is on the vehicle's place.
function healthRing(vehicle, viewSide, mapSide) {
    const half = Math.round((RING_SIZE * iconScale(viewSide, false)) / 2);
    const ring = element("div", "minimap__ring");
    if (vehicle.healthPart) {
        const health = element("div", `minimap__health minimap__health__${vehicle.side}`);
        health.style.setProperty("--minimap-health", `${100 * vehicle.healthPart}%`);
        ring.appendChild(health);
    }
    putAt(ring, vehicle, mapSide);
    ring.style.width = `${2 * half}px`;
    ring.style.height = `${2 * half}px`;
    ring.style.marginLeft = `${-half}px`;
    ring.style.marginTop = `${-half}px`;
    return ring;
}

function vehicleMark(vehicle, viewSide, mapSide, atlas) {
    if (!vehicle.iconWidth) {
        const plain = element("div", `minimap__plain minimap__plain__${vehicle.side}`);
        putAt(plain, vehicle, mapSide);
        return plain;
    }
    const icon = mark("minimap__icon", vehicle, mapSide, {
        width: vehicle.iconWidth,
        height: vehicle.iconHeight,
        anchorX: vehicle.anchorX,
        anchorY: vehicle.anchorY,
        scale: iconScale(viewSide, vehicle.side === RECORDER),
        radians: vehicle.rotation,
    });
    setImage(icon, atlas);
    icon.style.backgroundPosition = `${-vehicle.iconX}px ${-vehicle.iconY}px`;
    return icon;
}

// The vehicle's name at the right of its icon, at the left when the map ends before it does.
function vehicleName(vehicle, viewSide, mapSide) {
    const name = element("div", `minimap__name minimap__name__${vehicle.side}`, vehicle.name);
    const offset = NAME_OFFSET * iconScale(viewSide, false);
    const place = vehicle.x * mapSide;
    const width = viewEnv.remToPx(NAME_LETTER_REM * vehicle.name.length);
    if (place + offset + width > mapSide) {
        name.style.right = `${mapSide - place + offset}px`;
    } else {
        name.style.left = `${place + offset}px`;
    }
    name.style.top = `${Math.round(vehicle.y * mapSide)}px`;
    return name;
}

// Makes the minimap at the end of parent, the hits panel, once; gives the paths of the model it
// reads and its drawing.
export function mountMinimap(parent) {
    const title = element("div", "minimap__title");
    const zoomButtons = toggleGroup(
        ZOOMS.map((value) => ({ value, label: `x${value}` })),
        (value) => setZoom(value),
        "minimap__zoom"
    );
    const header = withChildren(element("div", "minimap__header"), [
        title,
        zoomButtons.root,
        element("div", "minimap__arrow"),
    ]);
    const map = element("div", "minimap__map");
    const view = withChildren(element("div", "minimap__view"), [map]);
    const room = withChildren(element("div", "minimap__room"), [view]);
    const root = withChildren(element("div", "minimap"), [header, room]);
    parent.appendChild(root);
    // The view's side in pixels; the map's is as many times larger as the zoom.
    let viewSide = 0;
    let zoom = ZOOMS[0];
    // The point of the map in the middle of the view, in parts of the map's side.
    let centerX = 0.5;
    let centerY = 0.5;
    // {x, y, centerX, centerY} where the map's drag started; null without a drag.
    let drag = null;
    let shownHitKey = "";

    // Puts the map under the view by its center, kept so that the map fills the view.
    function placeMap() {
        const half = 0.5 / zoom;
        const inside = (center) => Math.min(1 - half, Math.max(half, center));
        centerX = inside(centerX);
        centerY = inside(centerY);
        map.style.left = `${Math.round((0.5 - centerX * zoom) * viewSide)}px`;
        map.style.top = `${Math.round((0.5 - centerY * zoom) * viewSide)}px`;
    }

    function setDrag(started) {
        drag = started;
        view.classList.toggle("minimap__view__dragged", Boolean(drag));
    }

    // Takes the view's side and the zoom over to the nodes; the marks are drawn after it.
    function resize() {
        [view, map].forEach((node, index) => {
            const side = `${index ? viewSide * zoom : viewSide}px`;
            node.style.width = side;
            node.style.height = side;
        });
        view.classList.toggle("minimap__view__zoomed", zoom > 1);
        zoomButtons.show(zoom);
        placeMap();
    }

    // Takes the recorder's place for the view's middle, which stays when the map does not have it;
    // resize puts the map there.
    function centerOnRecorder(model) {
        const recorder = arrayItems(model.vehicles).find((vehicle) => vehicle.side === RECORDER);
        if (recorder) {
            centerX = recorder.x;
            centerY = recorder.y;
        }
    }

    function setZoom(value) {
        if (value === zoom || !window.model) {
            return;
        }
        zoom = value;
        centerOnRecorder(window.model.minimap);
        resize();
        draw(window.model.minimap);
    }

    function draw(model) {
        if (model.hitKey !== shownHitKey) {
            shownHitKey = model.hitKey;
            setDrag(null);
            centerOnRecorder(model);
            resize();
        }
        const mapSide = viewSide * zoom;
        title.textContent = model.title;
        root.classList.toggle("minimap__visible", Boolean(model.image));
        setImage(map, model.image);
        map.textContent = "";
        const vehicles = arrayItems(model.vehicles);
        vehicles
            .filter((vehicle) => vehicle.hasGunYaw)
            .forEach((vehicle) => map.appendChild(gunCorner(vehicle, viewSide, mapSide)));
        if (model.shotLine.side) {
            map.appendChild(shotLine(model.shotLine, mapSide));
        }
        vehicles
            .filter((vehicle) => vehicle.name)
            .forEach((vehicle) => map.appendChild(vehicleName(vehicle, viewSide, mapSide)));
        vehicles.forEach((vehicle) => {
            if (vehicle.hasHealth) {
                map.appendChild(healthRing(vehicle, viewSide, mapSide));
            }
            map.appendChild(vehicleMark(vehicle, viewSide, mapSide, model.atlas));
        });
    }

    // The zoom's buttons are in the header but do not fold the map; their clicks go on to the
    // document, which closes the open menus by them.
    header.addEventListener("click", (event) => {
        if (!zoomButtons.root.contains(event.target)) {
            root.classList.toggle("minimap__folded");
        }
    });
    view.addEventListener("mousedown", (event) => {
        event.preventDefault();
        if (event.buttons === 1 && zoom > 1) {
            setDrag({ x: event.clientX, y: event.clientY, centerX, centerY });
        }
    });
    window.addEventListener("mousemove", (event) => {
        if (drag) {
            const mapSide = viewSide * zoom;
            centerX = drag.centerX - (event.clientX - drag.x) / mapSide;
            centerY = drag.centerY - (event.clientY - drag.y) / mapSide;
            placeMap();
        }
    });
    window.addEventListener("mouseup", () => setDrag(null));
    new ResizeObserver(() => {
        viewSide = Math.min(room.clientWidth, room.clientHeight);
        resize();
        if (window.model) {
            draw(window.model.minimap);
        }
    }).observe(room);

    return {
        paths: ["minimap", "minimap.vehicles", "minimap.shotLine"],
        draw: (model) => draw(model.minimap),
    };
}
