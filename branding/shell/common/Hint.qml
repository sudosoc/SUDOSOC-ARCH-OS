import QtQuick
import QtQuick.Controls.Basic as C
import "skin.js" as Skin

// What a button is for, said after the pointer has rested on it. Put one inside
// anything that shows only a picture.
C.ToolTip {
    id: h
    delay: 450; timeout: 8000
    padding: 7; leftPadding: 12; rightPadding: 12
    contentItem: Text { text: h.text; color: Skin.text; font.family: Skin.body; font.pixelSize: Skin.small; textFormat: Text.PlainText }
    background: Item { Plate { anchors.fill: parent; size: "button"; fill: Skin.bg; line: Skin.border } }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Skin.quick } }
}
