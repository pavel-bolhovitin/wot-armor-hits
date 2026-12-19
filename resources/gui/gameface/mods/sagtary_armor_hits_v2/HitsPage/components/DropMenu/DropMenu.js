// Drop-down menu: the hits filter's (components/HitFilter/), the settings' (components/SettingsButton/).
// Its user places it and shows it while it is open; a click inside it stays there, a click
// outside its owner (the control that opens it and the menu) or Escape closes it: a click on
// another control closes it too.
// Its styles are in DropMenu.css.
import { element, withChildren } from "../../common/dom.js";
import { isDragEnding } from "../ScrollView/ScrollView.js";

const ESCAPE = 27;

// The menu with its children and className, the user's own class (its place, its width);
// close(), called on a click outside owner or Escape. A click inside the menu does not go on:
// its lines are made again when the model changes.
export function dropMenu(className, children, owner, close) {
    const menu = withChildren(element("div", `dropMenu ${className}`), children);
    menu.addEventListener("click", (event) => event.stopPropagation());
    document.addEventListener("click", (event) => {
        // A thumb dragged out of a list and let go is not a click elsewhere.
        if (!owner.contains(event.target) && !isDragEnding()) {
            close();
        }
    });
    document.addEventListener("keydown", (event) => {
        if (event.keyCode === ESCAPE) {
            close();
        }
    });
    return menu;
}

// A line of the menu: its parts in a row, lighter on hover; className adds the user's own class.
export function dropMenuItem(className, children) {
    return withChildren(element("div", `dropMenu__item ${className}`), children || []);
}
