// Settings button right of the battle selector: the icon opens the menu of the mod's settings
// below it (window.model.settingsMenu): its title, a setting a row, on or off; a click on a row
// turns it over (onToggle), the menu stays open. A click on the icon, elsewhere or Escape closes
// it.
// Its styles are in SettingsButton.css; the menu and the check box are components of their own.
import { element, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { checkBox } from "../CheckBox/CheckBox.js";
import { dropMenu, dropMenuItem } from "../DropMenu/DropMenu.js";

function settingNodes(items) {
    return items.map((item) => {
        const row = dropMenuItem("settingsButton__item", [
            checkBox(item.isOn, "settingsButton__box"),
            element("div", "settingsButton__label", item.label),
        ]);
        row.classList.toggle("settingsButton__itemOn", Boolean(item.isOn));
        // Handlers keep plain values: the model's items are destroyed when it is filled again.
        const key = item.key;
        row.addEventListener("click", () => window.model.settingsMenu.onToggle({ key }));
        return row;
    });
}

// Makes the button at the end of parent, once; gives the paths of the model it reads and its
// drawing.
export function mountSettingsButton(parent) {
    const title = element("div", "settingsButton__title");
    const items = element("div", "settingsButton__items");
    const root = withChildren(element("div", "settingsButton"), [element("div", "settingsButton__icon")]);
    const setOpen = (open) => root.classList.toggle("settingsButton__open", open);
    root.appendChild(dropMenu("settingsButton__menu", [title, items], root, () => setOpen(false)));
    root.addEventListener("click", () => setOpen(!root.classList.contains("settingsButton__open")));
    parent.appendChild(root);

    function draw(model) {
        title.textContent = model.title;
        items.textContent = "";
        withChildren(items, settingNodes(arrayItems(model.items)));
    }

    return {
        paths: ["settingsMenu", "settingsMenu.items"],
        draw: (model) => draw(model.settingsMenu),
    };
}
