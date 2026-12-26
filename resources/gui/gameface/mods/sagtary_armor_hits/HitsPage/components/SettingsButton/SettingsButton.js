// Settings button right of the battle selector: the icon opens the menu of the mod's settings
// below it (window.model.settingsMenu), from top to bottom:
// - the title;
// - the settings on or off, a check box each, some with a note under the label: a click turns one
//   over (onToggle), the menu stays open;
// - how the battles of each group of modes are kept: a row a group, its way at the right; a click
//   on the way opens the list of the ways under it, the chosen one marked; a click on a way chooses
//   it (onSaving) and closes the list, a click elsewhere in the menu closes it too;
// - the actions on the battle files, an icon and a label each: save the selected battle (onSave),
//   delete all the battles, which asks first in its place, with the client's choices: delete
//   (onDelete), cancel; each one off while it cannot be done;
// - the mod page: the bug, the like and the link, one link (onOpenModPage).
// A click on the icon, elsewhere or Escape closes the menu; it opens without a list of ways open
// and without the question.
// Its styles are in SettingsButton.css; the menu and the check box are components of their own.
import { element, withChildren } from "../../common/dom.js";
import { arrayItems } from "../../common/model.js";
import { checkBox } from "../CheckBox/CheckBox.js";
import { dropMenu, dropMenuItem } from "../DropMenu/DropMenu.js";

function settingNodes(items) {
    return items.map((item) => {
        const text = withChildren(element("div", "settingsButton__text"), [
            element("div", "settingsButton__label", item.label),
        ]);
        if (item.note) {
            text.appendChild(element("div", "settingsButton__note", item.note));
        }
        const row = dropMenuItem("settingsButton__item", [checkBox(item.isOn, "settingsButton__box"), text]);
        row.classList.toggle("settingsButton__itemOn", Boolean(item.isOn));
        // Handlers keep plain values: the model's items are destroyed when it is filled again.
        const key = item.key;
        row.addEventListener("click", () => window.model.settingsMenu.onToggle({ key }));
        return row;
    });
}

// The icon of an action, drawn of parts.
function actionIcon(parts) {
    return withChildren(element("div", "settingsButton__actionIcon"),
        parts.map((part) => element("div", `settingsButton__${part}`)));
}

// Makes the button at the end of parent, once; gives the paths of the model it reads and its
// drawing.
export function mountSettingsButton(parent) {
    const title = element("div", "settingsButton__title");
    const items = element("div", "settingsButton__items");
    const keepTitle = element("div", "settingsButton__keepTitle");
    const groups = element("div", "settingsButton__groups");
    const saveLabel = element("div", "settingsButton__actionLabel");
    const save = withChildren(element("div", "settingsButton__action"), [
        actionIcon(["disk", "diskShutter", "diskLabel"]), saveLabel,
    ]);
    const deleteLabel = element("div", "settingsButton__actionLabel");
    const remove = withChildren(element("div", "settingsButton__action settingsButton__delete"), [
        actionIcon(["binLid", "binHandle", "binBody"]), deleteLabel,
    ]);
    const confirmText = element("div", "settingsButton__confirmText");
    const confirmDelete = element("div", "settingsButton__choice settingsButton__choiceDelete");
    const confirmCancel = element("div", "settingsButton__choice");
    const confirm = withChildren(element("div", "settingsButton__confirm"), [
        confirmText,
        withChildren(element("div", "settingsButton__choices"), [confirmDelete, confirmCancel]),
    ]);
    const actions = withChildren(element("div", "settingsButton__actions"), [save, remove, confirm]);
    const bugs = element("div", "settingsButton__linkText");
    const like = element("div", "settingsButton__linkText");
    const open = element("div", "settingsButton__open");
    const link = withChildren(element("div", "settingsButton__link"), [
        element("div", "settingsButton__bug"),
        withChildren(element("div", "settingsButton__linkTexts"), [
            bugs,
            like,
            withChildren(element("div", "settingsButton__openLine"), [open, element("div", "settingsButton__external")]),
        ]),
    ]);
    const root = withChildren(element("div", "settingsButton"), [element("div", "settingsButton__icon")]);
    const { menu, isOpen, setOpen } = dropMenu("settingsButton__menu", [
        withChildren(element("div", "settingsButton__header"), [title]),
        items,
        withChildren(element("div", "settingsButton__keep"), [keepTitle, groups]),
        actions,
        link,
    ], root, "settingsButton__open");
    root.appendChild(menu);
    parent.appendChild(root);

    // The group whose list of ways is open, null for none.
    let openGroup = null;
    const setAsked = (asked) => actions.classList.toggle("settingsButton__asking", asked);
    const drawGroups = () => {
        const settingsMenu = window.model && window.model.settingsMenu;
        groups.textContent = "";
        if (settingsMenu) {
            withChildren(groups, groupNodes(arrayItems(settingsMenu.groups), arrayItems(settingsMenu.savings)));
        }
    };
    const setOpenGroup = (key) => {
        openGroup = key;
        drawGroups();
    };

    function groupNodes(groupItems, savings) {
        return groupItems.map((group) => {
            const chosen = savings.filter((saving) => saving.id === group.saving)[0];
            const value = withChildren(element("div", "settingsButton__value"), [
                element("div", "settingsButton__valueLabel", chosen ? chosen.label : ""),
                element("div", "settingsButton__caret"),
            ]);
            const row = withChildren(element("div", "settingsButton__group"), [
                element("div", "settingsButton__groupLabel", group.label), value,
            ]);
            const key = group.key;
            value.addEventListener("click", (event) => {
                // The menu's own click would close the list at once.
                event.stopPropagation();
                setOpenGroup(openGroup === key ? null : key);
            });
            if (openGroup === key) {
                row.classList.add("settingsButton__groupOpen");
                row.appendChild(withChildren(element("div", "settingsButton__ways"), savings.map((saving) => {
                    const way = element("div", "settingsButton__way", saving.label);
                    way.classList.toggle("settingsButton__wayChosen", saving.id === group.saving);
                    const id = saving.id;
                    way.addEventListener("click", (event) => {
                        event.stopPropagation();
                        openGroup = null;
                        window.model.settingsMenu.onSaving({ group: key, saving: id });
                    });
                    return way;
                })));
            }
            return row;
        });
    }

    root.addEventListener("click", () => {
        if (!isOpen()) {
            setAsked(false);
            setOpenGroup(null);
        }
        setOpen(!isOpen());
    });
    menu.addEventListener("click", () => {
        if (openGroup !== null) {
            setOpenGroup(null);
        }
    });
    // An action that is off takes no click.
    const isOff = (action) => action.classList.contains("settingsButton__disabled");
    save.addEventListener("click", () => {
        if (!isOff(save)) {
            window.model.settingsMenu.onSave();
        }
    });
    remove.addEventListener("click", () => setAsked(!isOff(remove)));
    confirmDelete.addEventListener("click", () => {
        setAsked(false);
        window.model.settingsMenu.onDelete();
    });
    confirmCancel.addEventListener("click", () => setAsked(false));
    link.addEventListener("click", () => window.model.settingsMenu.onOpenModPage());

    function draw(settingsMenu) {
        const texts = settingsMenu.texts;
        title.textContent = texts.title;
        keepTitle.textContent = texts.keepBattles;
        saveLabel.textContent = texts.saveBattle;
        deleteLabel.textContent = texts.deleteBattles;
        confirmText.textContent = texts.deleteConfirm;
        confirmDelete.textContent = texts.deleteChoice;
        confirmCancel.textContent = texts.cancelChoice;
        bugs.textContent = texts.modPageBugs;
        like.textContent = texts.modPageLike;
        open.textContent = `${texts.openModPage} · ${texts.modPageSite}`;
        items.textContent = "";
        withChildren(items, settingNodes(arrayItems(settingsMenu.items)));
        drawGroups();
        save.classList.toggle("settingsButton__disabled", !settingsMenu.canSave);
        remove.classList.toggle("settingsButton__disabled", !settingsMenu.canDelete);
        if (!settingsMenu.canDelete) {
            setAsked(false);
        }
    }

    return {
        paths: ["settingsMenu", "settingsMenu.texts", "settingsMenu.items", "settingsMenu.groups",
            "settingsMenu.savings"],
        draw: (rootModel) => draw(rootModel.settingsMenu),
    };
}
