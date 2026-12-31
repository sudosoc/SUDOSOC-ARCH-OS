import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin
import "glyphs.js" as Glyphs

// One of the glyphs of glyphs.js, on its 24 grid. Drawn by us and not taken
// from an icon theme, because the login screen runs as another user, before
// any icon theme has been chosen. "hot" is the colour of the red part; on a red
// or blue ground it is set to the colour of the rest.
Item {
    id: g
    property string name
    property color color: Skin.text
    property color hot: Qt.colorEqual(color, "#FFFFFF") ? color : Skin.line
    property real weight: 1.9
    readonly property var part: (Glyphs.PATHS[name] || "").split("|")
    implicitWidth: 24; implicitHeight: 24
    Shape {
        width: 24; height: 24
        scale: g.width / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: "transparent"; strokeWidth: -1; fillColor: g.color; fillRule: ShapePath.OddEvenFill
            PathSvg { path: g.part[2] || "" }
        }
        ShapePath {
            strokeColor: "transparent"; strokeWidth: -1; fillColor: g.hot
            PathSvg { path: g.part[3] || "" }
        }
        ShapePath {
            strokeColor: g.part[0] ? g.color : "transparent"; strokeWidth: g.weight; fillColor: "transparent"
            joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.SquareCap
            PathSvg { path: g.part[0] || "" }
        }
        ShapePath {
            strokeColor: g.part[1] ? g.hot : "transparent"; strokeWidth: g.weight; fillColor: "transparent"
            joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.SquareCap
            PathSvg { path: g.part[1] || "" }
        }
    }
}
