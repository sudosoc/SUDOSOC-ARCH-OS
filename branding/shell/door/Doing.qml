import QtQuick

// The row of small buttons: sleep, switch user, keyboard...
Row {
    id: r
    required property var door
    spacing: 4
    Repeater {
        model: r.door.buttons
        SlantButton { required property var modelData; glyph: modelData[0]; label: modelData[1]; onClicked: r.door.press(modelData[0]) }
    }
}
