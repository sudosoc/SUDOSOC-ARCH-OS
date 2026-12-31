import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// One line across the foot of the screen.
Item {
    id: card
    required property var door
    property bool open: true
    property real room: 0
    property alias secret: entry.secret
    Item {
        width: parent.width; height: Math.max(128, row.implicitHeight + 28)
        y: card.open ? parent.height - card.room - height : parent.height + 8
        visible: y < card.height
        Behavior on y { enabled: card.door.moves; NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
        Rectangle { anchors.fill: parent; color: Skin.bg; opacity: .9 }
        Rectangle { width: parent.width; height: 2; color: Skin.line }
        Rectangle { width: parent.width; height: 14; y: -14; gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Qt.alpha(Skin.line, .22) } } }
        RowLayout {
            id: row
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 56; rightMargin: 56 }
            spacing: 20
            Avatar { Layout.preferredWidth: 84; Layout.preferredHeight: 84; source: card.door.face }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 0
                Text { Layout.fillWidth: true; text: card.door.name; color: Skin.text; font.family: Skin.head; font.pixelSize: 28; font.weight: Font.DemiBold; elide: Text.ElideRight }
                Text { Layout.fillWidth: true; text: card.door.says; color: Skin.muted; font.family: Skin.body; font.pixelSize: 14; elide: Text.ElideRight }
            }
            Entry { id: entry; Layout.preferredWidth: 380; Layout.maximumWidth: 380; door: card.door; quiet: true }
            Doing { door: card.door }
        }
    }
}
