import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// What every sign-in card has in it: the box, what is said about it, and
// whatever the login screen adds (a name to type, a session to choose).
ColumnLayout {
    id: e
    required property var door
    property alias secret: field
    property bool plain: false
    property bool centred: false
    property bool quiet: false               // no room for the message when there is none
    spacing: 0
    Loader { Layout.fillWidth: true; Layout.bottomMargin: item ? 12 : 0; sourceComponent: e.door.above; visible: !!item }
    Item {
        Layout.fillWidth: true; implicitHeight: 48
        SecretField {
            id: field
            width: parent.width; visible: !e.door.free; plain: e.plain
            onAccepted: e.door.submit()
            onTextChanged: e.door.touched()
        }
        SlantButton { visible: e.door.free; anchors.horizontalCenter: e.centred ? parent.horizontalCenter : undefined; width: 160; height: 46; glyph: "next"; label: "Unlock"; primary: true; onClicked: e.door.submit() }
    }
    Text {
        Layout.topMargin: 12; Layout.fillWidth: true; Layout.preferredHeight: e.quiet && !text ? 0 : 40
        wrapMode: Text.Wrap; text: e.door.note; textFormat: Text.PlainText
        horizontalAlignment: e.centred ? Text.AlignHCenter : Text.AlignLeft
        color: e.door.bad ? Skin.error : Skin.warning; font.family: Skin.body; font.pixelSize: 14
    }
    Loader { Layout.fillWidth: true; sourceComponent: e.door.below; visible: !!item }
}
