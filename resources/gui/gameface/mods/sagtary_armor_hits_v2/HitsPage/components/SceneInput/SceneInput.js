// The mouse over the 3D scene, under the page's components: the space between them passes the
// mouse to the hangar, like the client's SceneWrapper. A drag with the left button turns the
// camera by the mouse's move in pixels (window.model.scene.onMoveSpace), the wheel zooms it by a
// fixed step; onMouseOver3dScene tells when the mouse comes over the scene and leaves it.
// Its styles are in SceneInput.css.
import { element } from "../../common/dom.js";

// The client's wheel step.
const WHEEL_STEP = 600;

function moveSpace(dx, dy, dz) {
    if (window.model) {
        window.model.scene.onMoveSpace({ dx, dy, dz });
    }
}

function setOverScene(isOver3dScene) {
    if (window.model) {
        window.model.scene.onMouseOver3dScene({ isOver3dScene });
    }
}

// Makes the layer as the first child of parent, under the others, once; it reads nothing of the
// model.
export function mountSceneInput(parent) {
    const root = element("div", "sceneInput");
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    const setDragging = (isDragging) => {
        dragging = isDragging;
        root.classList.toggle("sceneInput__down", isDragging);
    };
    root.addEventListener("mousedown", (event) => {
        event.preventDefault();
        if (event.buttons === 1) {
            setDragging(true);
            lastX = event.clientX;
            lastY = event.clientY;
        }
    });
    root.addEventListener("mousemove", (event) => {
        event.preventDefault();
        if (!dragging) {
            return;
        }
        const dx = event.clientX - lastX;
        const dy = event.clientY - lastY;
        lastX = event.clientX;
        lastY = event.clientY;
        if (dx || dy) {
            moveSpace(dx, dy, 0);
        }
    });
    window.addEventListener("mouseup", () => setDragging(false));
    root.addEventListener("wheel", (event) => {
        event.preventDefault();
        moveSpace(0, 0, event.deltaY < 0 ? -WHEEL_STEP : WHEEL_STEP);
    });
    root.addEventListener("mouseover", () => setOverScene(true));
    root.addEventListener("mouseout", () => {
        setOverScene(false);
        setDragging(false);
    });
    parent.insertBefore(root, parent.firstChild);
    return { paths: [], draw: () => {} };
}
