import QtQuick
import "skin.js" as Skin

// A pane of frosted glass. mist is what it looks through.
Item {
    id: g
    property var mist
    property real radius: 22
    property real warm: 0                    // how red it is
    property real press: 0                   // how hard it is pressed
    property color tint: Qt.alpha(Skin.surface, .34)
    property color hot: Skin.accent
    property real rim: 1
    readonly property bool day: Qt.color(Skin.bg).hslLightness > .5
    Loader {
        anchors.fill: parent
        sourceComponent: g.mist && g.mist.works ? pane : plate
    }
    Component {
        id: pane
        ShaderEffect {
            property var mist: g.mist.seen
            property real radius: g.radius
            property vector2d size: Qt.vector2d(width, height)
            property color tint: g.tint
            property color hot: g.hot
            property real press: g.press
            property real warm: g.warm * (g.day ? 2.3 : 1)
            property real rim: g.rim
            // Which way is down differs between the ways of drawing.
            property real down: GraphicsInfo.api === GraphicsInfo.Vulkan ? 1 : 0
            vertexShader: "glass/pane.vert.qsb"
            fragmentShader: "glass/pane.frag.qsb"
        }
    }
    Component {
        id: plate
        Rectangle {
            radius: Math.min(g.radius, height / 2)
            color: g.press > .3 || g.warm > .6 ? g.hot : Qt.alpha(Skin.surface, .86)
            border.color: g.warm > .1 || g.press > .1 ? Skin.line : Skin.border
        }
    }
}
