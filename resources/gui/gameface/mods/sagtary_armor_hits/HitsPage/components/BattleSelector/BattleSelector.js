// Battle selector (window.model.battleSelector): the card of the selected battle; a click on it
// opens the list of the battles under it, the newest first, a row for each day; a click on the
// card again, elsewhere or Escape closes it. A click on a battle of the list selects it
// (onSelect) and closes the list. The button at the list's end adds older battles (onShowMore):
// the list stays open where it is scrolled to.
// Without battles the card shows only the empty title. The list is a scroll view.
// Its styles are in BattleSelector.css.
import { element, setImage, withChildren } from "../../common/dom.js";
import { closeOnEscape } from "../../common/escape.js";
import { arrayItems } from "../../common/model.js";
import { isDragEnding, ScrollView } from "../ScrollView/ScrollView.js";

// The class of the result after the map's name, by the battle's result.
const RESULT_CLASSES = {
    win: "battleSelector__resultWin",
    lose: "battleSelector__resultLose",
    draw: "battleSelector__resultDraw",
};

function picture(className, path) {
    const node = element("div", className);
    setImage(node, path);
    return node;
}

// The map's name and the result after it; no result when it is not known.
function titleRow(battle, nameClass) {
    return withChildren(element("div", "battleSelector__titleRow"), [
        element("div", nameClass, battle.mapName),
        element("div", `battleSelector__result ${RESULT_CLASSES[battle.result] || ""}`, battle.resultText),
    ]);
}

function cardNodes(battle) {
    return [
        picture("battleSelector__mapImage", battle.mapImage),
        withChildren(element("div", "battleSelector__info"), [
            titleRow(battle, "battleSelector__mapName"),
            element("div", "battleSelector__vehicle", battle.vehicleName),
        ]),
        element("div", "battleSelector__time", battle.time),
        element("div", "battleSelector__arrow"),
    ];
}

function listItem(battle, isSelected, onPick) {
    const item = withChildren(element("div", "battleSelector__item"), [
        element("div", "battleSelector__itemBg"),
        picture("battleSelector__itemImage", battle.mapImage),
        withChildren(element("div", "battleSelector__itemInfo"), [
            titleRow(battle, "battleSelector__itemMap"),
            element("div", "battleSelector__vehicle", battle.vehicleName),
        ]),
        element("div", "battleSelector__itemTime", battle.time),
    ]);
    item.classList.toggle("battleSelector__itemSelected", isSelected);
    // Handlers keep plain values: the model's items are destroyed when it is filled again.
    const id = battle.id;
    item.addEventListener("click", () => onPick(id));
    return item;
}

// The battles come newest first: a day row starts each day; day is the one the list ends with.
function listNodes(battles, day, selected, onPick) {
    const nodes = [];
    battles.forEach((battle) => {
        if (battle.day !== day) {
            day = battle.day;
            nodes.push(element("div", "battleSelector__day", day));
        }
        nodes.push(listItem(battle, battle === selected, onPick));
    });
    return nodes;
}

// Makes the selector at the end of parent, once; gives the paths of the model it reads and its
// drawing.
export function mountBattleSelector(parent) {
    const card = element("div", "battleSelector__card");
    const items = element("div");
    const more = element("div", "battleSelector__more");
    const list = withChildren(element("div", "battleSelector__list scrollView"), [
        withChildren(element("div", "scrollView__content"), [
            withChildren(element("div", "battleSelector__items"), [items, more]),
        ]),
    ]);
    const root = withChildren(element("div", "battleSelector battleSelector__empty"), [card, list]);
    parent.appendChild(root);
    new ScrollView(list);

    const isOpen = () => root.classList.contains("battleSelector__open");
    const setOpen = (open) => {
        root.classList.toggle("battleSelector__open", open && !root.classList.contains("battleSelector__empty"));
    };
    card.addEventListener("click", () => setOpen(!isOpen()));
    // A click in the list does not go on: its rows are made again when the model changes.
    list.addEventListener("click", (event) => event.stopPropagation());
    document.addEventListener("click", (event) => {
        // A thumb dragged out of the list and let go is not a click elsewhere.
        if (!root.contains(event.target) && !isDragEnding()) {
            setOpen(false);
        }
    });
    closeOnEscape(isOpen, () => setOpen(false));
    more.addEventListener("click", () => window.model.battleSelector.onShowMore());

    const pick = (id) => {
        setOpen(false);
        window.model.battleSelector.onSelect({ id });
    };
    // The list drawn: the selected battle's id, the battles' ids, the last one's day.
    let drawn = { selectedId: "", ids: [], day: null };

    // Older battles are added after those drawn, which stay: the list keeps its scroll.
    function drawList(battles, selected) {
        const ids = battles.map((battle) => battle.id);
        const isLonger = drawn.selectedId === selected.id && drawn.ids.length > 0
            && drawn.ids.every((id, index) => id === ids[index]);
        if (!isLonger) {
            items.textContent = "";
            drawn = { selectedId: selected.id, ids: [], day: null };
        }
        withChildren(items, listNodes(battles.slice(drawn.ids.length), drawn.day, selected, pick));
        drawn.ids = ids;
        drawn.day = battles[battles.length - 1].day;
    }

    function draw(model) {
        const battles = arrayItems(model.battles);
        const selected = battles.find((battle) => battle.id === model.selectedId);
        root.classList.toggle("battleSelector__empty", !selected);
        card.textContent = "";
        more.textContent = model.moreText;
        more.classList.toggle("battleSelector__moreOff", !model.moreText);
        if (!selected) {
            setOpen(false);
            items.textContent = "";
            drawn = { selectedId: "", ids: [], day: null };
            card.appendChild(element("div", "battleSelector__emptyTitle", model.emptyTitle));
            return;
        }
        withChildren(card, cardNodes(selected));
        drawList(battles, selected);
    }

    return {
        paths: ["battleSelector", "battleSelector.battles"],
        draw: (model) => draw(model.battleSelector),
    };
}
