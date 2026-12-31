import QtQuick
import org.kde.kwin

// The window manager sees the corner that is touched and the fingers on the
// touchpad, and says which it was. What happens then is looked up by
// sudosoc-hands, so this never has to be loaded again when that changes; only
// which spots are in use is read here.
Item {
    id: root
    property var on: []
    function look() { root.on = String(KWin.readConfig("on", "")).split(",").filter(x => x) }
    Component.onCompleted: look()
    Connections { target: Options; function onConfigChanged() { root.look() } }

    DBusCall {
        id: tell
        service: "com.sudosoc.search"; path: "/runner"; dbusInterface: "com.sudosoc.hands"; method: "Do"
        // By its name: "arguments" alone is what a function was called with.
        function spot(k) { tell.arguments = [k]; tell.call() }
    }
    readonly property var edges: ({
        "top-left": ScreenEdgeHandler.TopLeftEdge, "top": ScreenEdgeHandler.TopEdge, "top-right": ScreenEdgeHandler.TopRightEdge, "right": ScreenEdgeHandler.RightEdge,
        "bottom-right": ScreenEdgeHandler.BottomRightEdge, "bottom": ScreenEdgeHandler.BottomEdge, "bottom-left": ScreenEdgeHandler.BottomLeftEdge, "left": ScreenEdgeHandler.LeftEdge
    })
    Instantiator {
        model: root.on.filter(k => root.edges[k] !== undefined)
        delegate: ScreenEdgeHandler {
            required property string modelData
            edge: root.edges[modelData]; mode: ScreenEdgeHandler.Pointer
            onActivated: tell.spot(modelData)
        }
    }
    readonly property var swipes: ({ "3-up": [SwipeGestureHandler.Direction.Up, 3], "3-down": [SwipeGestureHandler.Direction.Down, 3] })
    Instantiator {
        model: root.on.filter(k => root.swipes[k] !== undefined)
        delegate: SwipeGestureHandler {
            required property string modelData
            direction: root.swipes[modelData][0]; fingerCount: root.swipes[modelData][1]
            onActivated: tell.spot(modelData)
        }
    }
    readonly property var pinches: ({
        "3-in": [PinchGestureHandler.Direction.Contracting, 3], "3-out": [PinchGestureHandler.Direction.Expanding, 3],
        "4-in": [PinchGestureHandler.Direction.Contracting, 4], "4-out": [PinchGestureHandler.Direction.Expanding, 4]
    })
    Instantiator {
        model: root.on.filter(k => root.pinches[k] !== undefined)
        delegate: PinchGestureHandler {
            required property string modelData
            direction: root.pinches[modelData][0]; fingerCount: root.pinches[modelData][1]
            onActivated: tell.spot(modelData)
        }
    }
}
