import QtQuick
import QtQuick.Window

// The sheet on X11, where a window can simply be put there.
Window {
    id: win
    property alias host: sheet.host
    property alias sh: sheet.sh
    property alias from: sheet.from
    readonly property bool up: sheet.up
    color: "transparent"; visible: false
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    function show_() {
        const s = win.screen;
        x = s.virtualX; y = s.virtualY; width = s.width; height = s.height;
        visible = true; raise(); requestActivate(); sheet.open();
    }
    function shut() { sheet.close() }
    Sheet { id: sheet; anchors.fill: parent; onGone: win.visible = false }
}
