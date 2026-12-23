// Hit details on the right of the page (window.model.hitDetails): the cards of the chosen hit's
// attacker and target (components/VehicleCard/), then its numbers in sections: an icon, a value
// and its name, the rows that explain it; under the last one the modules and the crew the hit
// damaged (components/DamagedDevices/). A value that is not of the battle but counted now is
// underlined with dashes. On a low screen the whole of it scrolls. Hidden without a hit.
// Its styles are in HitDetails.css.
import { element, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { hideTooltip } from "../../common/tooltip.js";
import { damagedDevices } from "../DamagedDevices/DamagedDevices.js";
import { hitIcon } from "../HitIcon/HitIcon.js";
import { ScrollView } from "../ScrollView/ScrollView.js";
import { shellPlate } from "../ShellPlate/ShellPlate.js";
import { vehicleCard } from "../VehicleCard/VehicleCard.js";

// The sections with the damage log's icons (components/HitIcon/); the others have the mod's own.
const LOG_ICONS = { damage: "damage", crits: "critical" };

function sectionIcon(kind) {
    return LOG_ICONS[kind]
        ? hitIcon(LOG_ICONS[kind], "received")
        : element("div", `hitDetails__icon hitDetails__icon__${kind}`);
}

// A value in its column, the text alone underlined when it is counted.
function valueCell(className, { valueText, isCounted }) {
    return withChildren(element("div", className), [
        element("span", isCounted ? "hitDetails__counted" : "", valueText),
    ]);
}

function sectionNode(section, model) {
    const title = withChildren(element("div", "hitDetails__title"), [element("span", "", section.title)]);
    if (section.kind === "penetration" && model.shellText) {
        title.appendChild(shellPlate(model.shellText, model.isGoldShell, model.isSpgShell, "hitDetails__shell"));
    }
    const head = withChildren(element("div", "hitDetails__head"), [
        sectionIcon(section.kind),
        valueCell("hitDetails__value", section),
        title,
    ]);
    const rows = arrayItems(section.rows).map((row) =>
        withChildren(element("div", "hitDetails__row"), [
            valueCell("hitDetails__rowValue", row),
            element("div", "hitDetails__rowLabel", row.label),
        ])
    );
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
