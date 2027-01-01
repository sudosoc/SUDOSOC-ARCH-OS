import QtQuick
import "skin.js" as Skin

// The one surface: round at every corner, with a line of light on its edge.
// size says which of the three corners it has: a window or popup, a card, or a
// button and whatever else is that small.
Rectangle {
    id: plate
    property string size: "button"
    property color fill: Skin.surface
    property color line: Skin.rim
    property bool lit: true                  // the light along the top edge
    radius: Math.min(height / 2, size === "window" ? Skin.rw : size === "card" ? Skin.rc : Skin.rb)
    color: fill
    border.color: line
    Behavior on color { ColorAnimation { duration: Skin.quick } }
    Behavior on border.color { ColorAnimation { duration: Skin.quick } }
    Rectangle {
        visible: plate.lit && plate.height > 20 && plate.border.color.a > 0
        x: plate.radius; y: 1; width: Math.max(0, plate.width - 2 * plate.radius); height: 1
        gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "transparent" } GradientStop { position: .5; color: "#2EFFFFFF" } GradientStop { position: 1; color: "transparent" } }
    }
}
