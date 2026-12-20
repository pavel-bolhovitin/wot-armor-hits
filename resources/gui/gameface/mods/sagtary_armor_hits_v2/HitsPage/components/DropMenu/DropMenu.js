// Drop-down menu: the hits filter's (components/HitFilter/), the settings' (components/SettingsButton/),
// the overlay select's (components/OverlaySelect/). Its owner (the control that opens it and the
// menu) has the open class while the menu is open; its user places it and shows it by that class.
// A click inside it stays there, a click outside its owner or Escape closes it: a click on another
// control closes it too; Escape closes the open menus before the page (common/escape.js).
// Its styles are in DropMenu.css.
import { element, withChildren } from "../../common/dom.js";
import { closeOnEscape } from "../../common/escape.js";
import { isDragEnding } from "../ScrollView/ScrollView.js";

// The menu with its children and className, the user's own class (its place, its width), open
// while owner has openClass: { menu, isOpen(), setOpen(open) }. A click inside the menu does not
// go on: its lines are made again when the model changes.
export function dropMenu(className, children, owner, openClass) {
    const menu = withChildren(element("div", `dropMenu ${className}`), children);
    const isOpen = () => owner.classList.contains(openClass);
    const setOpen = (open) => owner.classList.toggle(openClass, open);
    menu.addEventListener("click", (event) => event.stopPropagation());
    document.addEventListener("click", (event) => {
        // A thumb dragged out of a list and let go is not a click elsewhere.
        if (!owner.contains(event.target) && !isDragEnding()) {
            setOpen(false);
        }
    });
    closeOnEscape(isOpen, () => setOpen(false));
    return { menu, isOpen, setOpen };
}

// A line of the menu: its parts in a row, lighter on hover; className adds the user's own class.
export function dropMenuItem(className, children) {
    return withChildren(element("div", `dropMenu__item ${className}`), children || []);
}
