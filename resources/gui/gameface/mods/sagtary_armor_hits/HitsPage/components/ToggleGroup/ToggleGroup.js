// Toggle group: buttons in a row, one of them always on (the minimap's zoom). Text only, no frames;
// the accent's color marks the one that is on.
// Its styles are in ToggleGroup.css.
import { element, withChildren } from "../../common/dom.js";

// The group of the options, [{ value, label }], with className, the user's own class (its place):
// { root, show(value) }. A click on a button calls onPick(value); the user shows the picked one.
export function toggleGroup(options, onPick, className) {
    const buttons = options.map(({ value, label }) => {
        const button = element("div", "toggleGroup__button", label);
        button.addEventListener("click", () => onPick(value));
        return button;
    });
    return {
        root: withChildren(element("div", `toggleGroup ${className}`), buttons),
        show: (value) =>
            buttons.forEach((button, index) =>
                button.classList.toggle("toggleGroup__on", options[index].value === value)
            ),
    };
}
