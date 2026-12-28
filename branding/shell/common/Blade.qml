import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// The sign-in column: a black plate whose free edge is the slash.
Item {
    id: blade
    property real lean: height * 0.17
    default property alias content: body.data
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillGradient: LinearGradient {
                x1: 0; y1: 0; x2: blade.width; y2: 0
                GradientStop { position: 0; color: Qt.alpha(Skin.bg, .97) }
                GradientStop { position: 1; color: Qt.alpha(Skin.bg, .86) }
            }
            strokeColor: "transparent"
            startX: 0; startY: 0
            PathLine { x: blade.width; y: 0 }
            PathLine { x: blade.width - blade.lean; y: blade.height }
            PathLine { x: 0; y: blade.height }
        }
    }
    Repeater {                         // the edge: one hard line and its glow
        model: 4
        Shape {
            anchors.fill: parent
            opacity: [1, .22, .10, .05][index]
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Skin.line; fillColor: "transparent"
                strokeWidth: [2, 8, 20, 44][index]; capStyle: ShapePath.FlatCap
                startX: blade.width; startY: 0
                PathLine { x: blade.width - blade.lean; y: blade.height }
            }
        }
    }
    Item { id: body; anchors.fill: parent }
}
