import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// A button leaning at the angle of the slash.
Item {
    id: b
    property string glyph
    property string label
    property bool primary: false
    property real lean: height * 0.32
    readonly property bool hot: area.containsMouse || activeFocus
    signal clicked()
    implicitWidth: 60; implicitHeight: 44
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: label
    Accessible.onPressAction: clicked()
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
    Keys.onSpacePressed: clicked()

    component Face: Shape {
        id: face
        property color fill
        property color line
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: face.fill; strokeColor: face.line
            strokeWidth: 1; joinStyle: ShapePath.MiterJoin
            startX: b.lean; startY: 0
            PathLine { x: b.width; y: 0 }
            PathLine { x: b.width - b.lean; y: b.height }
            PathLine { x: 0; y: b.height }
            PathLine { x: b.lean; y: 0 }
        }
    }
    Face { visible: !b.hot; fill: b.primary ? Skin.accent : Skin.surface2; line: Skin.border }
    Face { visible: b.hot; fill: b.primary ? Skin.line : Skin.deep; line: Skin.line }
    Glyph {
        anchors.centerIn: parent
        width: Math.min(24, b.height * .5); height: width
        name: b.glyph; color: b.primary ? "#FFFFFF" : b.hot ? Skin.seltext : Skin.text
    }
    MouseArea {
        id: area; anchors.fill: parent; hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: b.clicked()
    }
    Hint { text: b.label; visible: b.label !== "" && area.containsMouse }
}
