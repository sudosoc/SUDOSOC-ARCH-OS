import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// The box one draws on the desktop to choose what is in it: red glass with the
// two cut corners, and the slash on both of them. Plasma's own box is under it
// and does the choosing; this one is only looked at.
Item {
    id: b
    required property Item box
    parent: box.parent
    x: box.x; y: box.y; width: box.width; height: box.height; z: box.z + 1
    readonly property real k: Math.min(14, width / 3, height / 3)
    Component.onCompleted: box.opacity = 0
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: Qt.alpha(Skin.line, .13); strokeColor: Qt.alpha(Skin.line, .85); strokeWidth: 1; joinStyle: ShapePath.MiterJoin
            startX: b.k; startY: 0
            PathLine { x: b.width; y: 0 }
            PathLine { x: b.width; y: b.height - b.k }
            PathLine { x: b.width - b.k; y: b.height }
            PathLine { x: 0; y: b.height }
            PathLine { x: 0; y: b.k }
            PathLine { x: b.k; y: 0 }
        }
        ShapePath {
            fillColor: "transparent"; strokeColor: Skin.line; strokeWidth: b.k > 6 ? 3 : 0; capStyle: ShapePath.FlatCap
            PathMove { x: 0; y: b.k }
            PathLine { x: b.k; y: 0 }
            PathMove { x: b.width; y: b.height - b.k }
            PathLine { x: b.width - b.k; y: b.height }
        }
    }
    Text {
        visible: b.width > 90 && b.height > 60
        anchors { right: parent.right; top: parent.top; margins: 7 }
        text: Math.round(b.width) + " x " + Math.round(b.height)
        color: "#FFFFFF"; opacity: .75; font.family: Skin.head; font.pixelSize: 11
        style: Text.Outline; styleColor: "#80000000"
    }
}
