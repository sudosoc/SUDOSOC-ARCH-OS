import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// The first of the cards, and the one that is used when another cannot be
// drawn: nothing in it depends on anything outside this folder.
Item {
    id: card
    required property var door
    property bool open: true
    property real room: 0
    property bool mirrored: false              // the same, from the other side
    property alias secret: entry.secret
    Item {
        id: slab
        width: Math.max(540, parent.width * .37); height: parent.height
        x: card.mirrored ? (card.open ? parent.width - width : parent.width + 60) : (card.open ? 0 : -width - 60)
        visible: card.mirrored ? x < card.width + 50 : x > -width - 50
        Behavior on x { enabled: card.door.moves; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Blade { anchors.fill: parent; transform: Scale { xScale: card.mirrored ? -1 : 1; origin.x: slab.width / 2 } }
        Image { x: card.mirrored ? parent.width - width - 56 : 56; y: 50; source: "images/lockup.svg"; sourceSize.height: 34 }
        ColumnLayout {
            x: card.mirrored ? parent.width - width - 56 : 56
            y: Math.max(100, (parent.height - card.room - height) / 2)
            width: 350; spacing: 0
            Avatar { visible: card.height - card.room > 560; Layout.alignment: card.mirrored ? Qt.AlignRight : Qt.AlignLeft; Layout.preferredWidth: 116; Layout.preferredHeight: 116; source: card.door.face }
            Text { Layout.topMargin: 24; Layout.fillWidth: true; horizontalAlignment: card.mirrored ? Text.AlignRight : Text.AlignLeft; text: card.door.name; color: Skin.text; font.family: Skin.head; font.pixelSize: 34; font.weight: Font.DemiBold; elide: Text.ElideRight }
            Text { Layout.bottomMargin: 24; Layout.fillWidth: true; horizontalAlignment: card.mirrored ? Text.AlignRight : Text.AlignLeft; text: card.door.says; color: Skin.muted; font.family: Skin.body; font.pixelSize: 15 }
            Entry { id: entry; Layout.fillWidth: true; door: card.door }
        }
        Doing { visible: card.room === 0 || card.height > 700; door: card.door; x: card.mirrored ? parent.width - width - 52 : 52; anchors { bottom: parent.bottom; bottomMargin: 48 + card.room } }
    }
}
