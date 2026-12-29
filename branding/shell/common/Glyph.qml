import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin
import "glyphs.js" as Glyphs

// Line glyphs on a 24 grid, mitred like everything else. Drawn by us and
// not taken from an icon theme, because the login screen runs as another
// user, before any icon theme has been chosen.
Item {
    id: g
    property string name
    property color color: Skin.text
    property real weight: 1.7
    implicitWidth: 24; implicitHeight: 24
    Shape {
        width: 24; height: 24
        scale: g.width / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: g.color; strokeWidth: g.weight; fillColor: "transparent"
            joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.SquareCap
            PathSvg { path: Glyphs.PATHS[g.name] || "" }
        }
    }
}
