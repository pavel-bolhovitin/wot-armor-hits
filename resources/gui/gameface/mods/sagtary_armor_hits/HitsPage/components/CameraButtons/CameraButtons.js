// Camera buttons in the scene bar, right of the overlay select (window.model.cameraButtons),
// after a short line: the shooter view's toggle (onShooterView), its icon in the accent while it
// is on, and the camera's reset (onResetCamera). Icons only, their names in the client's simple
// tooltips (OpenWG Gameface's libs/views.js).
// Its styles are in CameraButtons.css.
import { hideTooltip, showTooltip } from "../../../../libs/views.js";
import { element, withChildren } from "../../common/dom.js";

// A button of an icon; label() gives the name of its tooltip.
function iconButton(kind, label, onClick) {
    const button = withChildren(element("div", `cameraButtons__button cameraButtons__${kind}`), [
        element("div", "cameraButtons__icon"),
    ]);
    button.addEventListener("click", onClick);
    button.addEventListener("mouseenter", () => showTooltip(label(), ""));
    button.addEventListener("mouseleave", () => hideTooltip());
    return button;
}

// Makes the buttons at the end of parent, once; gives the paths of the model they read and their
// drawing.
export function mountCameraButtons(parent) {
    const model = () => window.model.cameraButtons;
    const shooter = iconButton("shooter", () => model().shooterViewLabel, () => model().onShooterView());
    const reset = iconButton("reset", () => model().resetLabel, () => model().onResetCamera());
    withChildren(parent, [element("div", "cameraButtons__divider"), shooter, reset]);

    return {
        paths: ["cameraButtons"],
        draw: (page) => shooter.classList.toggle("cameraButtons__on", Boolean(page.cameraButtons.isShooterView)),
    };
}
