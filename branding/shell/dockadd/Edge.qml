import QtQuick
import QtQuick.Window
import org.kde.layershell as LayerShell

// A strip a few pixels high at the bottom of the screen, in the middle, that
// calls the dock up. Plasma has an edge of its own, one pixel high; in a
// virtual machine the pointer often leaves the window before it gets there.
Window {
    id: edge
    signal touched()
    signal left()
    property real wanted: 600
    width: wanted; height: 5
    color: "transparent"
    visible: true
    // Said outright: a window declared inside a panel otherwise belongs to it,
    // and a panel with a visible window of its own never hides.
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    LayerShell.Window.scope: "sudosoc-dock-edge"
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.NoButton
        onEntered: edge.touched()
        onExited: edge.left()
    }
}
