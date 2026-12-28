import QtQuick
import "skin.js" as Skin

// Between the login screen and the desktop. The ring closes as Plasma
// reports each stage, so it is a progress bar and not a decoration.
Rectangle {
    id: root
    color: Skin.bg
    property int stage: 0
    readonly property real u: Math.min(width, height) / 1080

    Image {
        anchors.fill: parent; source: "images/background.jpg"
        fillMode: Image.PreserveAspectCrop; opacity: .20; asynchronous: true
    }
    Item {
        id: group
        anchors.centerIn: parent; anchors.verticalCenterOffset: -60 * root.u
        width: 330 * root.u; height: width
        Halo { anchors.fill: parent; progress: Math.min(1, root.stage / 6) }
        Image {
            anchors.centerIn: parent; anchors.verticalCenterOffset: -8 * root.u
            source: "images/mark.svg"
            sourceSize: Qt.size(230 * root.u, 230 * root.u)
        }
    }
    Image {
        id: word
        anchors { horizontalCenter: parent.horizontalCenter; top: group.bottom; topMargin: 62 * root.u }
        source: "images/wordmark.svg"; sourceSize.width: 330 * root.u
    }
    Text {
        anchors { horizontalCenter: parent.horizontalCenter; top: word.bottom; topMargin: 20 * root.u }
        text: "PREPARING YOUR DESKTOP"
        color: Skin.muted; font.family: Skin.head; font.pixelSize: 15 * root.u; font.letterSpacing: 5 * root.u
    }
    opacity: 0
    Component.onCompleted: opacity = 1
    Behavior on opacity { NumberAnimation { duration: 350 } }
}
