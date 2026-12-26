// Hits list of the hits panel: a row a hit, its side as a bar and a faint gradient at its left,
// then its time and the order of the client's damage log; the chosen hit framed and scrolled into
// view. A click on a row chooses it (onHit); nothing else happens.
// Its styles are in HitList.css; the scroll view, the hit icons and the shell plates are
// components of their own.
import { element, withChildren } from "../../common/dom.js";
import { classIcon, hitIcon } from "../HitIcon/HitIcon.js";
import { ScrollView } from "../ScrollView/ScrollView.js";
import { shellPlate } from "../ShellPlate/ShellPlate.js";

// Rem a row takes: .hitList__row's height, its frame inside it (Gameface lays boxes out with the
// borders inside the height).
const HIT_ROW_REM = 28;

// A cell of a text, or of an icon or a plate: centered in the row's height, at the column's left.
function cell(text, content) {
    const node = element("div", content ? "hitList__cell hitList__cellBox" : "hitList__cell", text);
    if (content) {
        node.appendChild(content);
    }
    return node;
}

// The cells of a hit, by column: the order of the client's damage log after the time: damage,
// result, critical, shell, its mode (when the list has the column), class, vehicle; the player
// last.
function hitCells(hit, isSelected, hasShellModes) {
    const side = hit.side;
    const time = cell(hit.time);
    time.classList.toggle("hitList__cellSelected", isSelected);
    // The critical icon of a hit that damaged modules or crew.
    const critical = hitIcon("critical", side);
    critical.classList.toggle("hitList__criticalNone", !hit.hasCrits);
    const shell = shellPlate(hit.shellText, hit.isGoldShell, hit.isSpgShell);
    shell.title = hit.shellName;
    const cells = {
        time,
        // No damage when the hit took none.
        damage: cell(hit.damage ? String(hit.damage) : ""),
        // The hit that destroyed its target has the icon of a kill in place of its result's.
        result: cell(undefined, hitIcon(hit.isKill ? "kill" : hit.result, side)),
        critical: cell(undefined, critical),
        shell: cell(undefined, shell),
        class: cell(undefined, classIcon(hit.vehicleClass)),
        vehicle: cell(hit.vehicleName),
        player: cell(hit.playerName),
    };
    if (hasShellModes) {
        // The icon of the shell's mode; none on a row of an unknown mode.
        cells.shellMode = cell(undefined, element("div", hit.shellMode
            ? `hitList__shellMode hitList__shellMode__${hit.shellMode}` : "hitList__shellMode"));
    }
    return cells;
}

// Makes the list at the end of parent, once; gives its drawing.
export function mountHitList(parent) {
    const items = element("div", "hitList__items");
    const root = withChildren(element("div", "hitList scrollView"), [
        withChildren(element("div", "scrollView__content"), [items]),
    ]);
    parent.appendChild(root);
    const scroll = new ScrollView(root);

    // The list in columns, each as wide as its widest cell, so a cell wider in one row widens its
    // whole column, not its row: Gameface has no tables or grid. The rows under the columns, as
    // many and as high as their cells, draw the rows' sides and frames and take the hover and the
    // clicks: the columns let the mouse through. The vehicle and the player share the rest.
    function draw(hits, selectedHit, hasShellModes) {
        const names = ["time", "damage", "result", "critical", "shell"]
            .concat(hasShellModes ? ["shellMode"] : [])
            .concat(["class", "vehicle", "player"]);
        const columns = {};
        names.forEach((name) => {
            columns[name] = element("div", `hitList__column hitList__column__${name}`);
        });
        const rows = element("div", "hitList__rows");
        hits.forEach((hit, index) => {
            const isSelected = index === selectedHit;
            const row = withChildren(element("div", `hitList__row hitList__row__${hit.side}`), [
                element("div", "hitList__rowBar"),
            ]);
            row.classList.toggle("hitList__rowSelected", isSelected);
            row.addEventListener("click", () => window.model.hitsPanel.onHit({ index }));
            rows.appendChild(row);
            const cells = hitCells(hit, isSelected, hasShellModes);
            names.forEach((name) => columns[name].appendChild(cells[name]));
        });
        items.textContent = "";
        items.appendChild(rows);
        items.appendChild(withChildren(element("div", "hitList__columns"), names.map((name) => columns[name])));
        // The chosen hit in view (the steps, a filter changed). Its place comes from its index:
        // the rows are all as high, and Gameface lays the new rows out a few frames later.
        if (selectedHit >= 0 && selectedHit < hits.length) {
            const rowHeight = viewEnv.remToPx(HIT_ROW_REM);
            scroll.reveal(selectedHit * rowHeight, rowHeight);
        }
    }

    return { draw };
}
