// Hit details on the right of the page (window.model.hitDetails): the cards of the chosen hit's
// attacker and target (components/VehicleCard/), then its numbers in sections: an icon, a value
// and its name, the rows that explain it (a row may have an icon in place of its value, and a
// number after its name); under the last one the modules and the crew the hit damaged
// (components/DamagedDevices/). A value that is not of the battle but counted now is underlined
// with dashes. On a low screen the whole of it scrolls. Hidden without a hit.
// Its styles are in HitDetails.css.
import { element, setImage, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { hideTooltip } from "../../common/tooltip.js";
import { damagedDevices } from "../DamagedDevices/DamagedDevices.js";
import { hitIcon } from "../HitIcon/HitIcon.js";
import { ScrollView } from "../ScrollView/ScrollView.js";
import { shellPlate } from "../ShellPlate/ShellPlate.js";
import { vehicleCard } from "../VehicleCard/VehicleCard.js";

// The sections with the damage log's icons (components/HitIcon/); the others have the mod's own.
const LOG_ICONS = { damage: "damage", crits: "critical" };

// The damage of a hit that destroyed its target has the icon of a kill.
function sectionIcon(kind, isKill) {
    const logIcon = kind === "damage" && isKill ? "kill" : LOG_ICONS[kind];
    return logIcon
        ? hitIcon(logIcon, "received")
        : element("div", `hitDetails__icon hitDetails__icon__${kind}`);
}

// A value in its column, the text alone underlined when it is counted.
function valueCell(className, { valueText, isCounted }) {
    return withChildren(element("div", className), [
        element("span", isCounted ? "hitDetails__counted" : "", valueText),
    ]);
}

function rowNode(row) {
    const value = valueCell("hitDetails__rowValue", row);
    if (row.icon) {
        const icon = element("div", "hitDetails__rowIcon");
        setImage(icon, row.icon);
        value.appendChild(icon);
    }
    const label = withChildren(element("div", "hitDetails__rowLabel"), [element("span", "", row.label)]);
    if (row.count > 1) {
        label.appendChild(element("span", "hitDetails__rowCount", `\u00d7 ${row.count}`));
    }
    return withChildren(element("div", "hitDetails__row"), [value, label]);
}

function sectionNode(section, model) {
    const title = withChildren(element("div", "hitDetails__title"), [element("span", "", section.title)]);
    if (section.kind === "penetration" && model.shellText) {
        title.appendChild(shellPlate(model.shellText, model.isGoldShell, model.isSpgShell, "hitDetails__shell"));
    }
    const head = withChildren(element("div", "hitDetails__head"), [
        sectionIcon(section.kind, model.isKill),
        valueCell("hitDetails__value", section),
        title,
    ]);
    const rows = arrayItems(section.rows).map(rowNode);
    const node = element("div", `hitDetails__section hitDetails__section__${section.kind}`);
    node.classList.toggle("hitDetails__section__marked", Boolean(section.isMarked));
    return withChildren(node, [head, ...rows]);
}

// Makes the details at the end of parent, once; gives the paths of the model they read and their
// drawing.
export function mountHitDetails(parent) {
    const content = element("div", "");
    const root = withChildren(element("div", "hitDetails scrollView"), [
        withChildren(element("div", "scrollView__content"), [content]),
    ]);
    parent.appendChild(root);
    const scroll = new ScrollView(root);

    function draw(model) {
        root.classList.toggle("hitDetails__visible", Boolean(model.isVisible));
        hideTooltip();
        content.textContent = "";
        if (!model.isVisible) {
            return;
        }
        const tooltipIds = { contentId: model.tooltipContentId, decoratorId: model.tooltipDecoratorId };
        withChildren(content, [
            ...arrayItems(model.vehicles).map((vehicle, index) => vehicleCard(vehicle, index, tooltipIds)),
            ...arrayItems(model.sections).map((section) => sectionNode(section, model)),
        ]);
        const devices = arrayItems(model.devices);
        if (devices.length) {
            content.appendChild(damagedDevices(devices, arrayItems(model.tankParts)));
        }
        scroll.update();
    }

    return {
        paths: ["hitDetails", "hitDetails.vehicles", "hitDetails.sections", "hitDetails.devices", "hitDetails.tankParts"],
        draw: (model) => draw(model.hitDetails),
    };
}
