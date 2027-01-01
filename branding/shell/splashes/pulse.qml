import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// One beat after another, and the line that they leave.
Ground {
    id: root
    Image { id: mark; anchors.centerIn: parent; anchors.verticalCenterOffset: -150 * root.u; source: "images/mark.svg"; sourceSize: Qt.size(250 * root.u, 250 * root.u); SequentialAnimation on scale { loops: Animation.Infinite; NumberAnimation { to: 1.05; duration: 110; easing.type: Easing.OutQuad } NumberAnimation { to: 1; duration: 210 } NumberAnimation { to: 1.03; duration: 110 } NumberAnimation { to: 1; duration: 620; easing.type: Easing.OutCubic } } }
    Item {
        id: line
        anchors { left: parent.left; right: parent.right; top: mark.bottom; topMargin: 70 * root.u } height: 190 * root.u
        property real at: 0
        NumberAnimation on at { from: 0; to: 1; duration: 2100; loops: Animation.Infinite }
        readonly property real b: width / 4
        component Beat: Shape {
            id: bt
            property color ink
            property real wide
            width: line.width; height: line.height; preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: bt.ink; strokeWidth: bt.wide; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin
                PathSvg { path: { let s = "M 0," + line.height / 2, h = line.height; for (let i = 0; i < 4; ++i) { const x = i * line.b, w = line.b; s += " L " + (x + w * .34) + "," + h * .5 + " L " + (x + w * .38) + "," + h * .40 + " L " + (x + w * .42) + "," + h * .5 + " L " + (x + w * .46) + "," + h * .58 + " L " + (x + w * .5) + "," + h * .04 + " L " + (x + w * .545) + "," + h * .92 + " L " + (x + w * .58) + "," + h * .5 + " L " + (x + w * .66) + "," + h * .38 + " L " + (x + w * .72) + "," + h * .5 + " L " + (x + w) + "," + h * .5 } return s } }
            }
        }
        Beat { ink: Skin.surface2; wide: 2 * root.u }
        Item { width: line.width * line.at; height: parent.height; clip: true; Beat { ink: Skin.line; wide: 3.5 * root.u } Rectangle { anchors.right: parent.right; width: 260 * root.u; height: parent.height; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Qt.alpha(Skin.line, .18) } } } Rectangle { width: Math.max(0, parent.width - 620 * root.u); height: parent.height; color: Qt.alpha(Skin.bg, .6) } }
    }
    Image { id: word; anchors { horizontalCenter: parent.horizontalCenter; top: line.bottom; topMargin: 40 * root.u } source: "images/wordmark.svg"; sourceSize.width: 300 * root.u }
    Ground.Label { anchors { horizontalCenter: parent.horizontalCenter; top: word.bottom; topMargin: 20 * root.u } text: root.done ? "ALIVE" : "STARTING"; font.pixelSize: 16 * root.u }
}
