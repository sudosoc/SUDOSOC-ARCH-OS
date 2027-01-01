import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// The eclipse from behind the mark. progress runs 0 to 1; the same ring
// is drawn by the boot splash, so the two join without a seam.
Item {
    id: h
    property real progress: 1
    property color color: Skin.line
    property real thickness: Math.max(1.5, width * 0.008)
    Behavior on progress { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }   // its own: a ring that fills, not a movement

    Repeater {
        model: 5
        Shape {
            anchors.fill: parent
            opacity: [1, .30, .16, .08, .05][index]
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: h.color; fillColor: "transparent"
                strokeWidth: h.thickness * [1, 3.4, 7, 13, 22][index]
                capStyle: ShapePath.FlatCap
                PathAngleArc {
                    centerX: h.width / 2; centerY: h.height / 2
                    radiusX: h.width / 2; radiusY: h.width / 2
                    startAngle: -90; sweepAngle: 360 * h.progress
                }
            }
        }
    }
    Rectangle {                       // the part not reached yet
        anchors.fill: parent; radius: width / 2
        color: "transparent"; border.color: Skin.border; border.width: 1
        opacity: .5; z: -1
    }
}
