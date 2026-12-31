import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// A plate in the middle, with the face over its edge.
Item {
    id: card
    required property var door
    property bool open: true
    property real room: 0
    property alias secret: entry.secret
    Item {
        id: box
        anchors.horizontalCenter: parent.horizontalCenter
        width: 440; height: col.implicitHeight + 104
        y: Math.max(70, (parent.height - card.room - height) / 2 + 30) + (card.open ? 0 : 26)
        opacity: card.open ? 1 : 0; visible: opacity > 0
        Behavior on opacity { enabled: card.door.moves; NumberAnimation { duration: 220 } }
        Behavior on y { enabled: card.door.moves; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Plate { anchors.fill: parent; cut: 24; fill: Qt.alpha(Skin.bg, .82); line: Skin.border }
        Avatar { width: 124; height: 124; anchors.horizontalCenter: parent.horizontalCenter; y: -62; source: card.door.face }
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 40; topMargin: 76 }
            spacing: 0
            Text { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: card.door.name; color: Skin.text; font.family: Skin.head; font.pixelSize: 30; font.weight: Font.DemiBold; elide: Text.ElideRight }
            Text { Layout.fillWidth: true; Layout.bottomMargin: 22; horizontalAlignment: Text.AlignHCenter; text: card.door.says; color: Skin.muted; font.family: Skin.body; font.pixelSize: 14 }
            Entry { id: entry; Layout.fillWidth: true; door: card.door; centred: true }
            Doing { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6; door: card.door }
        }
    }
}
