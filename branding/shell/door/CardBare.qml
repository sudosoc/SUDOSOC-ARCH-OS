import QtQuick
import "skin.js" as Skin

// Only the box. The rest of the screen is yours.
Item {
    id: card
    required property var door
    property bool open: true
    property real room: 0
    property alias secret: entry.secret
    Column {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: card.room + 70 }
        spacing: 10
        opacity: card.open ? 1 : 0; visible: opacity > 0
        Behavior on opacity { enabled: card.door.moves; NumberAnimation { duration: 200 } }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: card.door.name; color: Skin.text; font.family: Skin.head; font.pixelSize: 20; font.weight: Font.DemiBold; style: Text.Raised; styleColor: "#90000000" }
        Entry { id: entry; width: 340; door: card.door; centred: true; quiet: true }
        Doing { anchors.horizontalCenter: parent.horizontalCenter; door: card.door }
    }
}
