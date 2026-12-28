import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// The plate: two opposite corners cut, and the cuts carry the red line.
Shape {
    id: plate
    property real cut: 14
    property color fill: Skin.surface
    property color line: Skin.border
    property color cutLine: Skin.line
    property real lineWidth: 1
    property bool slash: true
    preferredRendererType: Shape.CurveRenderer

    ShapePath {
        fillColor: plate.fill
        strokeColor: plate.line
        strokeWidth: plate.lineWidth
        joinStyle: ShapePath.MiterJoin
        startX: plate.cut; startY: 0
        PathLine { x: plate.width; y: 0 }
        PathLine { x: plate.width; y: plate.height - plate.cut }
        PathLine { x: plate.width - plate.cut; y: plate.height }
        PathLine { x: 0; y: plate.height }
        PathLine { x: 0; y: plate.cut }
        PathLine { x: plate.cut; y: 0 }
    }
    ShapePath {
        fillColor: "transparent"
        strokeColor: plate.slash ? plate.cutLine : "transparent"
        strokeWidth: plate.lineWidth + 0.6
        startX: 0; startY: plate.cut
        PathLine { x: plate.cut; y: 0 }
        PathMove { x: plate.width - plate.cut; y: plate.height }
        PathLine { x: plate.width; y: plate.height - plate.cut }
    }
}
