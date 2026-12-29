import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// Line glyphs on a 24 grid, mitred like everything else. Drawn here and
// not taken from an icon theme, because the login screen runs as another
// user, before any icon theme has been chosen.
Item {
    id: g
    property string name
    property color color: Skin.text
    property real weight: 1.7
    implicitWidth: 24; implicitHeight: 24
    readonly property var paths: ({
        "plus":    "M12,3.5 V20.5 M3.5,12 H20.5",
        "tick":    "M4,12.5 L10,18.5 L20.5,6",
        "edit":    "M4,20 L5.2,15 L16,4.2 L19.8,8 L9,18.8 Z M13.6,6.6 L17.4,10.4",
        "left":    "M15,4 L7,12 L15,20",
        "right":   "M9,4 L17,12 L9,20",
        "pin":     "M8,3.5 H16 L15,10 L18,13.5 H6 L9,10 Z M12,13.5 V21",
        "eye":     "M2.5,12 L7,7 H17 L21.5,12 L17,17 H7 Z M10,12 L12,10 L14,12 L12,14 Z",
        "power":   "M12,3 V12 M7,6 L4,10.5 V15 L8,20 H16 L20,15 V10.5 L17,6",
        "restart": "M19,8 L16,4.5 H8.5 L4,9 V15 L8.5,19.5 H15.5 L20,15 V12.5 M19.5,3 V8.5 H14",
        "sleep":   "M10,3.5 L5,8 V15.5 L9.5,20 H16 L20.5,15.5 L14.5,14 L10,9.5 Z",
        "hibernate": "M12,3 V21 M4,7.5 L20,16.5 M20,7.5 L4,16.5",
        "lock":    "M5,11 H19 V18 L16.5,20.5 H5 Z M8,11 V7 L10,4 H14 L16,7 V11",
        "logout":  "M10,4 H4 V20 H10 M9,12 H20 M15.5,7 L20.5,12 L15.5,17",
        "user":    "M12,3.5 L16,6 V10 L12,12.5 L8,10 V6 Z M4,20.5 V18 L8,14.5 H16 L20,18 V20.5 Z",
        "switch":  "M4,8 H19 M15,4 L19.5,8 M20,16 H5 M9,20 L4.5,16",
        "next":    "M4,12 H19 M13,5.5 L19.5,12 L13,18.5",
        "cancel":  "M5,5 L19,19 M19,5 L5,19",
        "caps":    "M12,4 L19,12 H15 V16 H9 V12 H5 Z M9,20 H15",
        "keyboard": "M3,6 H21 V16 L19,18 H3 Z M6.5,10 H8 M11,10 H12.5 M15.5,10 H17 M8,14 H16",
        "flask":   "M8.5,3 H15.5 M10,3 V9.5 L4,20.5 H20 L14,9.5 V3 M7,15.5 H17",
        "shield":  "M12,3 L20,6 L19,15 L12,21 L5,15 L4,6 Z M9,14.5 L15,8.5",
        "download": "M12,3.5 V15 M7,10.5 L12,15.5 L17,10.5 M4,17 V20.5 H20 V17",
        "terminal": "M3,5 H21 V17 L19,19 H3 Z M6.5,9 L9.5,12 L6.5,15 M12,15 H16.5",
        "camera":  "M3,7.5 H8 L9.5,5 H14.5 L16,7.5 H21 V17 L19,19 H3 Z M9.5,13 L12,10.5 L14.5,13 L12,15.5 Z",
        "chip":    "M7,7 H17 V15 L15,17 H7 Z M9.5,3.5 V7 M14.5,3.5 V7 M9.5,17 V20.5 M14.5,17 V20.5 M3.5,9.5 H7 M3.5,14.5 H7 M17,9.5 H20.5 M17,14.5 H20.5",
        "gear":    "M4,7 H13 M17,7 H20 M13,4.5 H17 V9.5 H13 Z M4,17 H7 M11,17 H20 M7,14.5 H11 V19.5 H7 Z",
        "session": "M3,5 H21 V15 L19,17 H3 Z M8,20.5 H16"
    })
    Shape {
        width: 24; height: 24
        scale: g.width / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: g.color; strokeWidth: g.weight; fillColor: "transparent"
            joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.SquareCap
            PathSvg { path: g.paths[g.name] || "" }
        }
    }
}
