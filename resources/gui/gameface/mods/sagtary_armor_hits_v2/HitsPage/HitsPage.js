// The mod's page: it mounts its components, then draws each one again when its part of the view
// model changes (common/model.js). A component is a folder of components/ with its script and
// style: mountX(parent) makes its nodes once and gives { paths, draw }. Escape closes the open
// menus, and without one the page (onClose) (common/escape.js).
import { listenToEscape } from "./common/escape.js";
import { observeModel } from "./common/model.js";
import { mountBattleSelector } from "./components/BattleSelector/BattleSelector.js";
import { mountCameraButtons } from "./components/CameraButtons/CameraButtons.js";
import { mountHitDetails } from "./components/HitDetails/HitDetails.js";
import { mountHitsPanel } from "./components/HitsPanel/HitsPanel.js";
import { mountMinimap } from "./components/Minimap/Minimap.js";
import { mountOverlaySelect } from "./components/OverlaySelect/OverlaySelect.js";
import { mountSceneInput } from "./components/SceneInput/SceneInput.js";
import { mountSettingsButton } from "./components/SettingsButton/SettingsButton.js";

// Like the client's armor page, the page tells the lobby it supports the full screen mode: the
// lobby gives the window the whole screen and draws its header and footer over it, not as opaque
// bars around it. The space they take comes as external paddings, put into the CSS variables
// --external-padding-top/right/bottom/left.
function applyExternalPaddings() {
    const paddings = viewEnv.getExternalPaddingsRem();
    const style = document.documentElement.style;
    style.setProperty("--external-padding-top", `${paddings.top}rem`);
    style.setProperty("--external-padding-right", `${paddings.right}rem`);
    style.setProperty("--external-padding-bottom", `${paddings.bottom}rem`);
    style.setProperty("--external-padding-left", `${paddings.left}rem`);
}

// The mouse over the 3D scene under everything; the left column: the battle selector, the hits
// panel under it with the minimap at its bottom; the settings right of the selector; the right
// column: the details of the chosen hit; the scene bar at the bottom: the overlay select, the
// camera buttons after it, left to right.
const page = document.querySelector(".hitsPage");
const content = document.querySelector(".hitsPage__content");
const left = document.querySelector(".hitsPage__left");
const right = document.querySelector(".hitsPage__right");
const sceneBar = document.querySelector(".hitsPage__sceneBar");
const battleSelector = mountBattleSelector(left);
const hitsPanel = mountHitsPanel(left);
const components = [
    mountSceneInput(page),
    battleSelector,
    hitsPanel,
    mountMinimap(hitsPanel.root),
    mountHitDetails(right),
    mountSettingsButton(content),
    mountOverlaySelect(sceneBar),
    mountCameraButtons(sceneBar),
];

engine.whenReady.then(() => {
    applyExternalPaddings();
    engine.on("self.onPaddingsUpdated", applyExternalPaddings);
    viewEnv.setFullscreenModeSupported(true);
    observeModel(components);
    listenToEscape(() => {
        if (window.model) {
            window.model.onClose();
        }
    });
});
