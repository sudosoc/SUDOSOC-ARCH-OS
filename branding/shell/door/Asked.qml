import QtQuick
import QtQuick.Layouts
import "skin.js" as Skin

// Who else is signed in, and a way to let somebody new in.
Item {
    id: a
    property var list: []                    // [{id, name, where}]
    property string trouble
    property bool shown: false
    signal pick(string id)
    anchors.fill: parent; visible: shown; z: 50
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: .6 }
    MouseArea { anchors.fill: parent; onClicked: a.shown = false }
    Item {
        anchors.centerIn: parent; width: 440; height: col.implicitHeight + 60
        Plate { anchors.fill: parent; cut: 20; fill: Skin.surface; line: Skin.border }
        MouseArea { anchors.fill: parent }
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 30 }
            spacing: 8
            Text { text: "Switch user"; color: Skin.text; font.family: Skin.head; font.pixelSize: 24; font.weight: Font.DemiBold }
            Text { Layout.fillWidth: true; Layout.bottomMargin: 8; wrapMode: Text.Wrap; text: "Your programs stay open behind the lock."; color: Skin.muted; font.family: Skin.body; font.pixelSize: 14 }
            Repeater {
                model: a.list.concat([{ id: "new", name: "Someone else", where: "The login screen opens beside this session" }])
                MouseArea {
                    id: r
                    required property var modelData
                    Layout.fillWidth: true; implicitHeight: 58; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    Accessible.role: Accessible.Button; Accessible.name: modelData.name
                    onClicked: a.pick(modelData.id)
                    Plate { anchors.fill: parent; cut: 10; slash: r.containsMouse; fill: r.containsMouse ? Skin.deep : Skin.surface2; line: r.containsMouse ? Skin.line : Skin.border }
                    Glyph { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 26; height: 26; name: r.modelData.id === "new" ? "plus" : "user"; color: r.containsMouse ? Skin.seltext : Skin.text }
                    Column {
                        x: 58; anchors.verticalCenter: parent.verticalCenter
                        Text { text: r.modelData.name; textFormat: Text.PlainText; color: r.containsMouse ? Skin.seltext : Skin.text; font.family: Skin.head; font.pixelSize: 17; font.weight: Font.DemiBold }
                        Text { text: r.modelData.where; textFormat: Text.PlainText; color: Skin.muted; font.family: Skin.body; font.pixelSize: 13 }
                    }
                }
            }
            Text { visible: text !== ""; Layout.fillWidth: true; wrapMode: Text.Wrap; text: a.trouble; color: Skin.warning; font.family: Skin.body; font.pixelSize: 14 }
        }
    }
}
