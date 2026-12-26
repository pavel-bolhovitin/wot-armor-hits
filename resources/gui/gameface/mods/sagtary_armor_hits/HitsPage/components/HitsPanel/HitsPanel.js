// Hits panel under the battle selector (window.model.hitsPanel): the hits of the selected battle
// on the recorder and by the recorder, in one list in time order. The header: the filter
// (components/HitFilter/); the chosen hit's place among the shown ones and the arrows that step
// through them, up to the one above, down to the one below (onStep). The list: components/HitList/.
// The minimap is mounted at its bottom by the page (components/Minimap/).
// The presenter fills the model again on every click. Hidden without a battle.
// Its styles are in HitsPanel.css.
import { element, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { mountHitFilter } from "../HitFilter/HitFilter.js";
import { mountHitList } from "../HitList/HitList.js";

// Makes the panel at the end of parent, once; gives its node, the paths of the model it reads
// and its drawing.
export function mountHitsPanel(parent) {
    const filterBox = element("div", "hitsPanel__filterBox");
    const position = element("div", "hitsPanel__position");
    const prev = element("div", "hitsPanel__step hitsPanel__prev");
    const next = element("div", "hitsPanel__step hitsPanel__next");
    const header = withChildren(element("div", "hitsPanel__header"), [
        filterBox,
        withChildren(element("div", "hitsPanel__nav"), [position, prev, next]),
    ]);
    const root = withChildren(element("div", "hitsPanel"), [header]);
    parent.appendChild(root);
    const filter = mountHitFilter(filterBox);
    const list = mountHitList(root);
    prev.addEventListener("click", () => window.model.hitsPanel.onStep({ delta: -1 }));
    next.addEventListener("click", () => window.model.hitsPanel.onStep({ delta: 1 }));

    function draw(model) {
        const isVisible = Boolean(model.isVisible);
        root.classList.toggle("hitsPanel__visible", isVisible);
        if (!isVisible) {
            filter.close();
            return;
        }
        filter.draw(model);
        const hits = arrayItems(model.hits);
        position.textContent = hits.length ? `${model.selectedHit + 1} / ${hits.length}` : "0 / 0";
        list.draw(hits, model.selectedHit, model.hasShellModes);
    }

    return {
        root,
        paths: ["hitsPanel", "hitsPanel.sides", "hitsPanel.results", "hitsPanel.hits"],
        draw: (model) => draw(model.hitsPanel),
    };
}
