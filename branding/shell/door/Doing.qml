import QtQuick

// The small buttons: sleep, switch user, keyboard...
Row {
    id: r
    required property var door
    property var mist
    property real side: 46
    property bool named: false               // with their names below
    spacing: named ? 34 : 10
    Repeater {
        model: r.door.buttons
        Round { required property var modelData; mist: r.mist; side: r.side; glyph: modelData[0]; label: r.named ? "" : modelData[1]; under: r.named ? modelData[1] : ""; onClicked: r.door.press(modelData[0]) }
    }
}
