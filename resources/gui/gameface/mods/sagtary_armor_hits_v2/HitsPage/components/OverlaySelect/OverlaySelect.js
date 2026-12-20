// Overlay select in the scene bar at the bottom (window.model.overlaySelect): the armor overlay on
// the hangar's vehicle, like the client's armor page. Its button: the icon, the chosen type, the
// arrow of its menu. A click opens the menu above it: the title, then the types, the chosen one
// marked; a click on a type chooses it (onSelect) and closes the menu; a click on the button,
// elsewhere or Escape closes it.
// Its styles are in OverlaySelect.css; the menu is a component of its own.
import { element, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { dropMenu, dropMenuItem } from "../DropMenu/DropMenu.js";

// A line of the menu a type; a click gives the type's id to onPick.
function overlayNodes(overlays, selectedId, onPick) {
    return overlays.map((item) => {
        const line = dropMenuItem("overlaySelect__item", [element("div", "overlaySelect__label", item.label)]);
        line.classList.toggle("overlaySelect__itemChosen", item.id === selectedId);
        // Handlers keep plain values: the model's items are destroyed when it is filled again.
        const id = item.id;
        line.addEventListener("click", () => onPick(id));
        return line;
    });
}

// Makes the select at the end of parent, once; gives the paths of the model it reads and its
// drawing.
export function mountOverlaySelect(parent) {
    const selected = element("div", "overlaySelect__selected");
    const button = withChildren(element("div", "overlaySelect__button"), [
        element("div", "overlaySelect__icon"),
        selected,
        element("div", "overlaySelect__caret"),
    ]);
    const title = element("div", "overlaySelect__title");
    const items = element("div", "overlaySelect__items");
    const root = withChildren(element("div", "overlaySelect"), [button]);
    const { menu, isOpen, setOpen } = dropMenu("overlaySelect__menu", [title, items], root, "overlaySelect__open");
    root.appendChild(menu);
    button.addEventListener("click", () => setOpen(!isOpen()));
    parent.appendChild(root);

    const pick = (id) => {
        setOpen(false);
        window.model.overlaySelect.onSelect({ id });
    };

    function draw(model) {
        const overlays = arrayItems(model.items);
        const chosen = overlays.filter((item) => item.id === model.selectedId)[0];
        selected.textContent = chosen ? chosen.label : "";
        title.textContent = model.title;
        items.textContent = "";
        withChildren(items, overlayNodes(overlays, model.selectedId, pick));
    }

    return {
        paths: ["overlaySelect", "overlaySelect.items"],
        draw: (model) => draw(model.overlaySelect),
    };
}
