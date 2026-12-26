// The Escape key on the page: it closes the open menus (the drop-down menus, the battle
// selector's list) and only when none is open the page.

const ESCAPE = 27;

// The menus Escape closes: { isOpen, close }.
const menus = [];

// Escape closes the menu while isOpen() tells it is open: close().
export function closeOnEscape(isOpen, close) {
    menus.push({ isOpen, close });
}

// Listens to Escape, once: it closes the open menus, else calls closePage().
export function listenToEscape(closePage) {
    document.addEventListener("keydown", (event) => {
        if (event.keyCode !== ESCAPE) {
            return;
        }
        const open = menus.filter((menu) => menu.isOpen());
        if (open.length) {
            open.forEach((menu) => menu.close());
        } else {
            closePage();
        }
    });
}
