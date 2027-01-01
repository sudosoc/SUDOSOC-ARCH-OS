import QtQuick
import "skin.js" as Skin

// The box one draws on the desktop to choose what is in it: a pane of red
// glass. Plasma's own box is under it and does the choosing; this one is only
// looked at.
Rectangle {
    id: b
    required property Item box
    parent: box.parent
    x: box.x; y: box.y; width: box.width; height: box.height; z: box.z + 1
    radius: Math.min(Skin.rc, width / 2, height / 2); antialiasing: true
    color: Qt.alpha(Skin.line, .13); border.color: Qt.alpha(Skin.line, .85)
    Component.onCompleted: box.opacity = 0
    Text {
        visible: b.width > 90 && b.height > 60
        anchors { right: parent.right; top: parent.top; margins: 10 }
        text: Math.round(b.width) + " x " + Math.round(b.height)
        color: "#FFFFFF"; opacity: .75; font.family: Skin.head; font.pixelSize: Skin.tiny
        style: Text.Outline; styleColor: "#80000000"
    }
}
