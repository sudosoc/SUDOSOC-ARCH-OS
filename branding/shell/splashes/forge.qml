import QtQuick
import "skin.js" as Skin

// The mark is put together: two plates of steel meet, and the slash goes through.
Ground {
    id: root
    Item {
        id: m
        anchors.centerIn: parent; anchors.verticalCenterOffset: -70 * root.u
        width: 360 * root.u; height: width
        property real meet: 0
        property real cut: 0
        property real flash: 0
        Image { source: "images/plate.svg"; width: parent.width; height: width; sourceSize: Qt.size(width, height); x: -260 * root.u * (1 - m.meet); opacity: m.meet }
        Image { source: "images/leg.svg"; width: parent.width; height: width; sourceSize: Qt.size(width, height); x: 260 * root.u * (1 - m.meet); y: 90 * root.u * (1 - m.meet); opacity: m.meet }
        Item { width: m.width * m.cut; height: m.height; clip: true; Image { source: "images/slash.svg"; width: m.width; height: width; sourceSize: Qt.size(width, height) } }
        Rectangle { anchors.centerIn: parent; width: 900 * root.u * m.flash; height: 3 * root.u; rotation: -42; color: "#FFFFFF"; opacity: 1 - m.flash; visible: m.flash > 0 && m.flash < 1 }
        Repeater {
            model: 14
            Rectangle {
                required property int index
                readonly property real a: index * 2.4
                visible: m.flash > 0 && m.flash < 1
                x: m.width / 2 + Math.cos(a) * m.flash * (120 + index * 17) * root.u; y: m.height / 2 + Math.sin(a) * m.flash * (120 + index * 17) * root.u + 160 * root.u * m.flash * m.flash
                width: 5 * root.u; height: width; radius: width / 2; color: index % 3 ? Skin.line : "#FFD9A0"; opacity: 1 - m.flash
            }
        }
        SequentialAnimation {
            running: true
            NumberAnimation { target: m; property: "meet"; to: 1; duration: 620; easing.type: Easing.OutExpo }
            PauseAnimation { duration: 90 }
            ParallelAnimation { NumberAnimation { target: m; property: "cut"; to: 1; duration: 240; easing.type: Easing.InQuad } NumberAnimation { target: m; property: "flash"; from: 0; to: 1; duration: 700; easing.type: Easing.OutCubic } }
        }
    }
    Image { id: word; anchors { horizontalCenter: parent.horizontalCenter; top: m.bottom; topMargin: 50 * root.u } source: "images/wordmark.svg"; sourceSize.width: 330 * root.u; opacity: m.cut }
    Row {
        anchors { horizontalCenter: parent.horizontalCenter; top: word.bottom; topMargin: 44 * root.u } spacing: 12 * root.u
        Repeater { model: 6; Rectangle { required property int index; width: 34 * root.u; height: 5 * root.u; color: index < root.stage ? Skin.line : Skin.surface2; Behavior on color { ColorAnimation { duration: 260 } } transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.6, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } } }
    }
}
