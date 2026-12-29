import QtQuick
import QtQuick.Window
import org.kde.layershell as LayerShell

// The sheet on Wayland: over everything, and it has the keyboard while it is up.
Window {
    id: win
    property alias host: sheet.host
    property alias sh: sheet.sh
    property alias from: sheet.from
    readonly property bool up: sheet.up
    color: "transparent"; visible: false
    transientParent: null
    flags: Qt.FramelessWindowHint
    LayerShell.Window.scope: "sudosoc-drawer"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    function show_() { visible = true; requestActivate(); sheet.open() }
    function shut() { sheet.close() }
    Sheet { id: sheet; anchors.fill: parent; onGone: win.visible = false }
}
