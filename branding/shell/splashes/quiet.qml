import QtQuick
import "skin.js" as Skin

// The name, and a line that fills.
Ground {
    id: root
    dim: 0
    Image { id: word; anchors.centerIn: parent; source: "images/wordmark.svg"; sourceSize.width: 420 * root.u }
    Rectangle {
        anchors { horizontalCenter: parent.horizontalCenter; top: word.bottom; topMargin: 46 * root.u } width: 420 * root.u; height: 2 * root.u; color: Skin.surface2
        Rectangle { height: parent.height; width: parent.width * root.part; color: Skin.line; Behavior on width { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } } }
    }
}
