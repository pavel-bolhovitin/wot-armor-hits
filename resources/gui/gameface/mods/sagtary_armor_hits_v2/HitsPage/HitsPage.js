// The mod's page: it mounts its components, then draws each one again when its part of the view
// model changes (common/model.js). A component is a folder of components/ with its script and
// style: mountX(parent) makes its nodes once and gives { paths, draw }.
import { observeModel } from "./common/model.js";
import { mountBattleSelector } from "./components/BattleSelector/BattleSelector.js";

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

const left = document.querySelector(".hitsPage__left");
const components = [mountBattleSelector(left)];

engine.whenReady.then(() => {
    applyExternalPaddings();
    engine.on("self.onPaddingsUpdated", applyExternalPaddings);
    viewEnv.setFullscreenModeSupported(true);
    observeModel(components);
});
