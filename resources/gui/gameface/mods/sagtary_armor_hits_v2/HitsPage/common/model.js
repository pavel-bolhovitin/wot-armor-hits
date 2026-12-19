// The view model as the page reads it (window.model), and its changes.

// The items of an array of the view model; they may come wrapped as {value: item}.
export function arrayItems(array) {
    const items = [];
    for (let index = 0; array && index < array.length; index++) {
        const item = array[index];
        items.push(item && item.value !== undefined ? item.value : item);
    }
    return items;
}

// Draws the components now and again on a change of their parts of the model. viewEnv tells a
// change of a path only to its own observers, not to those of the paths above it: a component
// names every path it reads (component.paths, under "model"). A change of the model itself draws
// them all.
export function observeModel(components) {
    const draw = (component) => {
        if (window.model) {
            component.draw(window.model);
        }
    };
    const rootID = viewEnv.addDataChangedCallback("model", 0, true);
    const observed = components.map((component) => ({
        component,
        ids: component.paths.map((path) => viewEnv.addDataChangedCallback(`model.${path}`, 0, true)),
    }));
    engine.on("viewEnv.onDataChanged", (data, indexes, changedIDs) => {
        const changed = (id) => changedIDs.indexOf(id) !== -1;
        observed.forEach(({ component, ids }) => {
            if (changed(rootID) || ids.some(changed)) {
                draw(component);
            }
        });
    });
    components.forEach(draw);
}
