import QtQuick
import "skin.js" as Skin

// A hand on glass. The light goes over it, and what it has read stays lit.
Ground {
    id: root
    property real light: .5                  // where the light is, 1 is the top
    SequentialAnimation on light { loops: Animation.Infinite; NumberAnimation { to: 1; duration: 1300; easing.type: Easing.InOutSine } NumberAnimation { to: 0; duration: 1300; easing.type: Easing.InOutSine } }
    property real read: root.part
    Behavior on read { NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }
    Item {
        id: pad
        anchors.centerIn: parent; anchors.verticalCenterOffset: -70 * root.u
        width: 470 * root.u; height: 560 * root.u
        Image { id: dim; anchors.fill: parent; source: "images/hand.svg"; sourceSize: Qt.size(width, height) }
        Item {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: parent.height * root.read; clip: true
            Image { anchors.bottom: parent.bottom; width: pad.width; height: pad.height; source: "images/hand-lit.svg"; sourceSize: Qt.size(width, height) }
        }
        // the light
        Item {
            width: parent.width * 1.16; x: -parent.width * .08; height: 2 * root.u; y: parent.height * (1 - root.light); visible: !root.done
            Rectangle { anchors.centerIn: parent; width: parent.width; height: 120 * root.u; gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: .5; color: Qt.alpha(Skin.line, .26) } GradientStop { position: 1; color: "transparent" } } }
            Rectangle { anchors.centerIn: parent; width: parent.width; height: 2.5 * root.u; color: Skin.line }
            Rectangle { anchors.centerIn: parent; width: parent.width * .7; height: 1.2 * root.u; color: "#FFFFFF"; opacity: .8 }
        }
        // the corners of the glass
        Repeater {
            model: 4
            Item {
                required property int index
                width: 46 * root.u; height: width; rotation: index * 90
                x: index === 1 || index === 2 ? pad.width + 24 * root.u - width : -24 * root.u; y: index > 1 ? pad.height + 24 * root.u - height : -24 * root.u
                Rectangle { width: parent.width; height: 3 * root.u; color: root.done ? Skin.success : Skin.line } Rectangle { width: 3 * root.u; height: parent.height; color: root.done ? Skin.success : Skin.line }
            }
        }
    }
    Ground.Label { id: says; anchors { horizontalCenter: parent.horizontalCenter; top: pad.bottom; topMargin: 64 * root.u } text: root.done ? "IDENTITY CONFIRMED" : "READING"; color: root.done ? Skin.success : Skin.text; font.pixelSize: 20 * root.u }
    Ground.Label { anchors { horizontalCenter: parent.horizontalCenter; top: says.bottom; topMargin: 12 * root.u } text: Math.round(root.read * 100) + " %"; font.pixelSize: 16 * root.u }
    Image { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 60 * root.u } source: "images/wordmark.svg"; sourceSize.width: 220 * root.u }
}
