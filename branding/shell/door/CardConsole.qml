import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// A console that asks who is there.
Item {
    id: card
    required property var door
    property bool open: true
    property real room: 0
    property alias secret: entry.secret
    readonly property string mono: "JetBrains Mono"
    component Line: Text { color: Skin.text; font.family: card.mono; font.pixelSize: 18; textFormat: Text.PlainText }
    Item {
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(760, parent.width - 80); height: col.implicitHeight + 86
        y: Math.max(40, (parent.height - card.room - height) / 2)
        opacity: card.open ? 1 : 0; visible: opacity > 0
        Behavior on opacity { enabled: card.door.moves; NumberAnimation { duration: 120 } }
        Plate { anchors.fill: parent; cut: 16; fill: Qt.alpha("#050608", .93); line: Skin.border }
        Rectangle { x: 16; y: 1; width: parent.width - 17; height: 34; color: Skin.surface2; opacity: .8 }
        Line { x: 24; y: 8; text: "tty1 - " + card.door.host; font.pixelSize: 13; color: Skin.muted }
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 28; topMargin: 56 }
            spacing: 6
            Line { text: "SUDOSOC ARCH OS (" + card.door.host + ")"; color: Skin.muted; font.pixelSize: 15 }
            Item { implicitHeight: 6 }
            RowLayout { spacing: 0; Line { text: card.door.host + " login: "; color: Skin.muted } Line { Layout.fillWidth: true; text: card.door.login || card.door.name; elide: Text.ElideRight } }
            RowLayout {
                Layout.fillWidth: true; spacing: 0
                Line { text: card.door.free ? "" : "Password: "; color: Skin.muted; Layout.alignment: Qt.AlignTop; Layout.topMargin: 12 }
                Entry { id: entry; Layout.fillWidth: true; door: card.door; plain: true; quiet: true; Component.onCompleted: secret.family = card.mono }
            }
            Line { text: card.door.says; color: Skin.line; font.pixelSize: 14 }
            Doing { Layout.topMargin: 14; door: card.door }
        }
    }
}
