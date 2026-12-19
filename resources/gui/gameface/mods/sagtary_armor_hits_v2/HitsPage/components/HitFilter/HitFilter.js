// Hits filter in the hits panel's header (window.model.hitsPanel): what the list shows (all hits,
// or the chosen side's mark and name, then the chosen results' icons) and the arrow of its menu.
// A click opens the menu over the list: the sides, then the results, a check box each with how
// many hits it has. A click on a line goes to the presenter (onSideFilter, onResultFilter), the
// menu stays open; a click on the filter, elsewhere or Escape closes it.
// Its styles are in HitFilter.css; the menu, the check box and the icons are components of their
// own.
import { element, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { checkBox } from "../CheckBox/CheckBox.js";
import { dropMenu, dropMenuItem } from "../DropMenu/DropMenu.js";
import { hitIcon } from "../HitIcon/HitIcon.js";

function sideMark(side) {
    return element("div", `hitFilter__sideMark hitFilter__sideMark__${side}`);
}

// The icon of a result: one for both sides (the damage is the red one).
function resultIcon(result) {
    return hitIcon(result, "received");
}

// What the list shows: the label of all hits while all sides are on, else the chosen side's mark
// and name; then the chosen results' icons, none while all results are on.
function summaryNodes(allHitsLabel, sides, results) {
    const nodes = [];
    const chosenSides = sides.filter((item) => item.id && item.isOn);
    if (!chosenSides.length) {
        nodes.push(element("div", "hitFilter__summaryText", allHitsLabel));
    }
    chosenSides.forEach((item) => {
        nodes.push(sideMark(item.id));
        nodes.push(element("div", "hitFilter__summaryText", item.label));
    });
    results.filter((item) => item.id && item.isOn).forEach((item) => nodes.push(resultIcon(item.id)));
    return nodes;
}

// A group of the menu: a line an item, 'All' (its id '') without a mark; a click gives the item's
// id to onPick.
function groupNodes(items, mark, onPick) {
    return items.map((item) => {
        const line = dropMenuItem("hitFilter__item", [
            checkBox(item.isOn, "hitFilter__box"),
            withChildren(element("div", "hitFilter__mark"), item.id ? [mark(item.id)] : []),
            element("div", "hitFilter__label", item.label),
            element("div", "hitFilter__count", String(item.count)),
        ]);
        line.classList.toggle("hitFilter__itemOn", Boolean(item.isOn));
        // Handlers keep plain values: the model's items are destroyed when it is filled again.
        const id = item.id;
        line.addEventListener("click", () => onPick(id));
        return line;
    });
}

// Makes the filter at the end of parent, once; gives its drawing and close(). The menu is placed
// under the panel's header (the panel is its positioned box).
export function mountHitFilter(parent) {
    const summary = element("div", "hitFilter__summary");
    const button = withChildren(element("div", "hitFilter__button"), [
        element("div", "hitFilter__icon"),
        summary,
        element("div", "hitFilter__caret"),
    ]);
    const sides = element("div", "hitFilter__group");
    const results = element("div", "hitFilter__group");
    const root = withChildren(element("div", "hitFilter"), [button]);
    const setOpen = (open) => root.classList.toggle("hitFilter__open", open);
    root.appendChild(dropMenu("hitFilter__menu", [sides, results], root, () => setOpen(false)));
    button.addEventListener("click", () => setOpen(!root.classList.contains("hitFilter__open")));
    parent.appendChild(root);

    function draw(model) {
        const sideItems = arrayItems(model.sides);
        const resultItems = arrayItems(model.results);
        summary.textContent = "";
        withChildren(summary, summaryNodes(model.allHitsLabel, sideItems, resultItems));
        sides.textContent = "";
        withChildren(sides, groupNodes(sideItems, sideMark, (id) => window.model.hitsPanel.onSideFilter({ id })));
        results.textContent = "";
        withChildren(results, groupNodes(resultItems, resultIcon, (id) => window.model.hitsPanel.onResultFilter({ id })));
    }

    return { draw, close: () => setOpen(false) };
}
