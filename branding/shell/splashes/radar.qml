import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// A sweep that finds the parts of the desktop, one for each that has started.
Ground {
    id: root
    Item {
        id: r
        anchors.centerIn: parent; anchors.verticalCenterOffset: -60 * root.u
        width: 560 * root.u; height: width
        property real at: 0
        NumberAnimation on at { from: 0; to: 360; duration: 2600; loops: Animation.Infinite }
        Repeater { model: 4; Rectangle { required property int index; anchors.centerIn: parent; width: r.width * (index + 1) / 4; height: width; radius: width / 2; color: "transparent"; border { width: 1; color: index === 3 ? Skin.line : Skin.border } opacity: index === 3 ? .9 : .6 } }
        Rectangle { anchors.centerIn: parent; width: parent.width; height: 1; color: Skin.border; opacity: .6 } Rectangle { anchors.centerIn: parent; height: parent.height; width: 1; color: Skin.border; opacity: .6 }
        Item {
            anchors.fill: parent; rotation: r.at
            Repeater { model: 26; Shape { required property int index; anchors.fill: parent; opacity: .30 * (1 - index / 26); preferredRendererType: Shape.CurveRenderer; ShapePath { strokeWidth: -1; fillColor: Skin.line; startX: r.width / 2; startY: r.height / 2; PathAngleArc { moveToStart: false; centerX: r.width / 2; centerY: r.height / 2; radiusX: r.width / 2; radiusY: radiusX; startAngle: -index * 2.6; sweepAngle: -2.8 } PathLine { x: r.width / 2; y: r.height / 2 } } } }
            Rectangle { x: r.width / 2; y: r.height / 2 - 1; width: r.width / 2; height: 2 * root.u; color: Skin.line }
        }
        Repeater {
            model: 6
            Item {
                id: blip
                required property int index
                readonly property real a: [20, 95, 150, 215, 275, 330][index]
                readonly property real d: [.34, .22, .40, .30, .43, .20][index]
                readonly property bool found: index < root.stage
                x: r.width / 2 + Math.cos(a * Math.PI / 180) * d * r.width; y: r.height / 2 + Math.sin(a * Math.PI / 180) * d * r.height
                opacity: found ? .35 + .65 * (1 - ((r.at - a + 720) % 360) / 360) : 0
                Rectangle { anchors.centerIn: parent; width: 12 * root.u; height: width; radius: width / 2; color: Skin.line }
                Rectangle { anchors.centerIn: parent; width: 34 * root.u; height: width; radius: width / 2; color: "transparent"; border { width: 1.5; color: Skin.line } }
                Text { x: 24 * root.u; y: -9 * root.u; text: ["SESSION", "WINDOWS", "SERVICES", "SHELL", "BAR", "DESKTOP"][blip.index]; color: Skin.text; font.family: Skin.head; font.pixelSize: 13 * root.u; font.letterSpacing: 2 * root.u }
            }
        }
        Rectangle { anchors.centerIn: parent; width: 120 * root.u; height: width; radius: width / 2; color: Skin.bg; border { width: 1; color: Skin.border } }
        Image { anchors.centerIn: parent; anchors.verticalCenterOffset: -4 * root.u; source: "images/mark.svg"; sourceSize: Qt.size(78 * root.u, 78 * root.u) }
    }
    Image { anchors { horizontalCenter: parent.horizontalCenter; top: r.bottom; topMargin: 50 * root.u } source: "images/wordmark.svg"; sourceSize.width: 280 * root.u }
}
