// The client's tooltips the page asks the view for (HitsPageView.getTooltipData), sent as OpenWG
// Gameface's libs/views.js sends its simple ones.

const TOOLTIP = 1;

// The ids of the tooltip that is shown, null without one.
let shownIds = null;

function sendTooltip(ids, event) {
    viewEnv.handleViewEvent(
        Object.assign(
            {
                __Type: "GFViewEventProxy",
                type: TOOLTIP,
                contentID: ids.contentId,
                decoratorID: ids.decoratorId,
                targetID: 0,
            },
            event
        )
    );
}

// Hides the shown tooltip. A node taken off the page gets no mouseleave: call it before the nodes
// with tooltips are drawn again.
export function hideTooltip() {
    if (shownIds) {
        sendTooltip(shownIds, { on: false });
        shownIds = null;
    }
}

// Shows the tooltip while the mouse is over the node. ids: { contentId, decoratorId } of the
// tooltip's window; args: the numbers the view finds the tooltip by.
export function tooltipOnHover(node, ids, args) {
    node.addEventListener("mouseenter", () => {
        shownIds = ids;
        sendTooltip(ids, {
            on: true,
            isMouseEvent: true,
            arguments: Object.keys(args).map((name) => ({ __Type: "GFValueProxy", name, number: args[name] })),
        });
    });
    node.addEventListener("mouseleave", hideTooltip);
}
