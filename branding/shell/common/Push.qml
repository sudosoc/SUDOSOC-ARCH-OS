import QtQuick
import "skin.js" as Skin

// The one button of the desktop's own windows: a picture, words, or both.
Item {
    id: b
    property string glyph
    property string label                    // what it is for, when it shows a picture alone
    property string text
    property bool primary: false
    property bool on: false
    property bool quiet: false               // nothing around it until the pointer comes
    readonly property bool hot: area.containsMouse || activeFocus
    signal clicked()
    implicitWidth: text ? row.width + 24 : 40; implicitHeight: 36
    activeFocusOnTab: true
    opacity: enabled ? 1 : .4
    Accessible.role: Accessible.Button
    Accessible.name: label || text
    Accessible.onPressAction: clicked()
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
    Keys.onSpacePressed: clicked()
    Plate {
        anchors.fill: parent
        fill: b.primary ? (b.hot ? Skin.line : Skin.accent) : b.on ? Skin.sel : b.hot ? Skin.near : b.quiet ? "transparent" : Skin.surface2
        line: b.primary || b.on ? Skin.line : b.quiet && !b.hot ? "transparent" : b.activeFocus ? Skin.line : Skin.border
        lit: !b.quiet || b.hot
        scale: area.pressed ? .96 : 1
        Behavior on scale { NumberAnimation { duration: Skin.quick; easing.type: Easing.OutCubic } }
    }
    Row {
        id: row
        anchors.centerIn: parent; spacing: 8
        Glyph { visible: b.glyph !== ""; width: Math.min(20, b.height * .5); height: width; anchors.verticalCenter: parent.verticalCenter; name: b.glyph; color: b.primary ? "#FFFFFF" : b.on ? Skin.seltext : Skin.text }
        Text { visible: b.text !== ""; text: b.text; anchors.verticalCenter: parent.verticalCenter; color: b.primary ? "#FFFFFF" : b.on ? Skin.seltext : Skin.text; font.family: Skin.body; font.pixelSize: Skin.small; font.weight: Font.Medium; textFormat: Text.PlainText }
    }
    MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    Hint { text: b.label; visible: b.label !== "" && area.containsMouse }
}
