// The button in the hangar footer, before the game menu button. OpenWG Gameface injects this script
// into the footer page; the model is the button's view model in Python (ui/footer_button.py).
import { MediaContext } from "../../libs/media.js";
import { ModelObserver } from "../../libs/model.js";
import { playSound } from "../../libs/sound.js";
import { hideTooltip, showTooltip } from "../../libs/views.js";

const BUTTON_CLASS = "sagtaryArmorHitsV2Button";

const media = MediaContext(false);
const model = ModelObserver("SagtaryArmorHitsV2FooterButton");

// The right margin of the footer's buttons; with an interface scale between 1x and 2x the footer
// adds space, so does the button.
function updateMargin(button) {
    let margin = 6;
    if (media.scale > 1 && media.scale < 2) {
        const offset = media.width * media.scale < 1366 ? 30 : 15;
        margin += offset / media.scale;
    }
    button.style.marginRight = `${margin}rem`;
}

function createButton() {
    const button = document.createElement("div");
    button.className = BUTTON_CLASS;
    button.addEventListener("click", () => {
        playSound("play");
        hideTooltip();
        model.model.onClick();
    });
    button.addEventListener("mouseenter", () => {
        playSound("highlight");
        showTooltip(model.model.title, model.model.description);
    });
    button.addEventListener("mouseleave", () => hideTooltip());
    updateMargin(button);
    return button;
}

engine.whenReady.then(() => {
    media.onUpdate(() => {
        const button = document.querySelector(`.${BUTTON_CLASS}`);
        if (button) {
            updateMargin(button);
        }
    });
    media.subscribe();
    model.subscribe();

    // The footer is a React page and can draw its DOM again: the button goes back when it is gone.
    const observer = new MutationObserver(() => {
        const menuButton = document.querySelector('div[data-test-id="menu"]');
        const section = menuButton?.parentNode;
        if (section && !section.querySelector(`.${BUTTON_CLASS}`)) {
            section.insertBefore(createButton(), menuButton);
        }
    });
    observer.observe(document.body, { childList: true, subtree: true });
});
