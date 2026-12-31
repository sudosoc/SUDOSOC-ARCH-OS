import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// Small, at the lower left, out of the way of the picture.
Item {
    id: card
    required property var door
    property bool open: true
    property real room: 0
    property alias secret: entry.secret
    Item {
        x: 56; width: 400; height: col.implicitHeight + 52
        y: parent.height - card.room - height - 56 + (card.open ? 0 : 24)
        opacity: card.open ? 1 : 0; visible: opacity > 0
        Behavior on opacity { enabled: card.door.moves; NumberAnimation { duration: 200 } }
        Behavior on y { enabled: card.door.moves; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
        Plate { anchors.fill: parent; cut: 18; fill: Qt.alpha(Skin.bg, .84); line: Skin.border }
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 26 }
            spacing: 0
            RowLayout {
                spacing: 16; Layout.bottomMargin: 18
                Avatar { Layout.preferredWidth: 68; Layout.preferredHeight: 68; source: card.door.face }
                ColumnLayout {
                    spacing: 0
                    Text { Layout.fillWidth: true; text: card.door.name; color: Skin.text; font.family: Skin.head; font.pixelSize: 24; font.weight: Font.DemiBold; elide: Text.ElideRight }
                    Text { Layout.fillWidth: true; text: card.door.says; color: Skin.muted; font.family: Skin.body; font.pixelSize: 13; elide: Text.ElideRight }
                }
            }
            Entry { id: entry; Layout.fillWidth: true; door: card.door; quiet: true }
            Doing { Layout.topMargin: 14; door: card.door }
        }
    }
}
