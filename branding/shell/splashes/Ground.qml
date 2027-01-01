import QtQuick
import "skin.js" as Skin

// What every splash stands on: the colour, the picture far behind it, and the
// way in. stage is set by Plasma, from 1 to 6, as the desktop comes together.
Rectangle {
    id: g
    property int stage: 0
    readonly property real u: Math.min(width, height) / 1080
    readonly property real part: Math.min(1, stage / 6)
    readonly property bool done: stage >= 6
    property real dim: .16
    default property alias things: room.data
    color: Skin.bg
    Image { anchors.fill: parent; source: "images/background.jpg"; fillMode: Image.PreserveAspectCrop; opacity: g.dim; asynchronous: true }
    Item { id: room; anchors.fill: parent; opacity: 0; Component.onCompleted: opacity = 1; Behavior on opacity { NumberAnimation { duration: 350 } } }
    component Label: Text { color: Skin.muted; font.family: Skin.head; font.letterSpacing: font.pixelSize * .3; horizontalAlignment: Text.AlignHCenter }
}
