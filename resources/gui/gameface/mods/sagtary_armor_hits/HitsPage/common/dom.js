// The page's nodes, made by the components' scripts: a component's markup is in its script.

// A node of a tag and a class, with its text when given.
export function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) {
        node.textContent = text;
    }
    return node;
}

// The node with the children put into it in order, so that a tree reads as nested calls.
export function withChildren(node, children) {
    children.forEach((child) => node.appendChild(child));
    return node;
}

// The node's background picture; none without a path.
export function setImage(node, path) {
    node.style.backgroundImage = path ? `url(${path})` : "none";
}
