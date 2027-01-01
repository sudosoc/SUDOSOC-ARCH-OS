import QtQuick
import "skin.js" as Skin

// A button of glass: a disc, or a pill when it has words in it.
Item {
    id: b
    property var mist
    property string glyph
    property string label                    // said when the pointer is on it
    property string words                    // or written in it
    property string under                    // or written below it
    property real side: 46
    property bool warm: false
    signal clicked()
    implicitWidth: words ? row.implicitWidth + side * .74 : side
    implicitHeight: side + (under ? 26 : 0)
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: label || words || under
    Keys.onPressed: e => { if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter].includes(e.key)) { b.clicked(); e.accepted = true } }
    Glass {
        width: parent.width; height: b.side; mist: b.mist; radius: b.side / 2
        warm: b.warm ? 1 : 0; press: tap.pressed ? 1 : tap.containsMouse || b.activeFocus ? .28 : 0
        Behavior on press { NumberAnimation { duration: 130 } }
        scale: tap.pressed ? .94 : 1
        Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutBack } }
    }
    Row {
        id: row
        x: (parent.width - width) / 2; y: (b.side - height) / 2; spacing: 10
        Glyph { visible: b.glyph !== ""; anchors.verticalCenter: parent.verticalCenter; width: b.side * .44; height: width; name: b.glyph; color: b.warm ? "#FFFFFF" : Skin.text }
        Text { visible: b.words !== ""; anchors.verticalCenter: parent.verticalCenter; text: b.words; color: b.warm ? "#FFFFFF" : Skin.text; font.family: Skin.head; font.pixelSize: b.side < 50 ? 15 : 17; font.weight: Font.DemiBold }
    }
    Text { visible: b.under !== ""; anchors.horizontalCenter: parent.horizontalCenter; y: b.side + 8; text: b.under; color: tap.containsMouse ? Skin.text : Skin.muted; font.family: Skin.body; font.pixelSize: 14 }
    MouseArea { id: tap; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    Hint { text: b.label; visible: b.label !== "" && tap.containsMouse }
}
