import QtQuick
import "skin.js" as Skin

// The picture behind, frosted over, and what typing does to it. Every pane of
// glass on the screen looks through this one. Where nothing can draw it - no
// graphics at all - "works" is false, and the panes are plain plates.
Item {
    id: m
    property Item under                      // the picture
    property real frost: 1                   // how much of it is seen over the picture
    property real dim: .3
    property real grey: 0
    property color tint: Skin.bg
    property bool calm: false                // no waves
    readonly property bool works: GraphicsInfo.api !== GraphicsInfo.Software && GraphicsInfo.api !== GraphicsInfo.Unknown && !!under
    readonly property Item seen: works ? out_ : null

    // A wave from a place, both from 0 to 1. A letter of the real keyboard always
    // starts it at the same place: it says that something was typed, not what.
    property int turn: 0
    // Over a picture that is not frosted, typing breathes on it for a moment.
    property real puff: 0
    NumberAnimation { id: breath; target: m; property: "puff"; to: 0; easing.type: Easing.InOutQuad }
    function wave(x, y, strength, long) {
        if (calm || !works) return;
        const d = [a0, a1, a2, a3, a4, a5][turn = (turn + 1) % 6];
        d.go(x, y, strength, long || 1150);
        breath.from = Math.min(1, Math.max(puff, .35 + Math.abs(strength) * .25)); breath.duration = long || 1150; breath.restart();
    }
    component Drop: QtObject {
        id: d
        property real x: 0
        property real y: 0
        property real age: 1
        property real force: 0
        readonly property vector4d v: Qt.vector4d(x, y, age, force)
        property NumberAnimation run: NumberAnimation { target: d; property: "age"; from: 0; to: 1; easing.type: Easing.OutQuad }
        function go(px, py, f, t) { run.stop(); x = px; y = py; force = f; run.duration = t; run.start() }
    }
    Drop { id: a0 } Drop { id: a1 } Drop { id: a2 } Drop { id: a3 } Drop { id: a4 } Drop { id: a5 }

    ShaderEffectSource { id: small; sourceItem: m.works ? m.under : null; textureSize: Qt.size(480, 270); width: 480; height: 270; visible: false; smooth: true }
    component Pass: ShaderEffect {
        property var source
        property vector2d way
        width: 480; height: 270; visible: false; blending: false
        layer { enabled: m.works; smooth: true; textureSize: Qt.size(480, 270) }
        fragmentShader: "glass/blur.frag.qsb"
    }
    Pass { id: p1; source: small; way: Qt.vector2d(1 / 480, 0) }
    Pass { id: p2; source: p1; way: Qt.vector2d(0, 1 / 270) }
    Pass { id: p3; source: p2; way: Qt.vector2d(2.1 / 480, 0) }
    Pass { id: p4; source: p3; way: Qt.vector2d(0, 2.1 / 270) }
    ShaderEffect {
        id: mix
        width: 960; height: 540; visible: false; blending: false
        property var source: p4
        property real aspect: m.width / Math.max(1, m.height)
        property real grey: m.grey
        property real dim: m.dim
        property real light: 0
        property color tint: m.tint
        property color glow: Skin.line
        property vector4d d0: a0.v
        property vector4d d1: a1.v
        property vector4d d2: a2.v
        property vector4d d3: a3.v
        property vector4d d4: a4.v
        property vector4d d5: a5.v
        fragmentShader: "glass/mist.frag.qsb"
    }
    ShaderEffectSource { id: out_; anchors.fill: parent; sourceItem: m.works ? mix : null; textureSize: Qt.size(960, 540); smooth: true; opacity: m.frost + (1 - m.frost) * m.puff; visible: m.works }
    // the same with nothing to blur
    Rectangle { anchors.fill: parent; visible: !m.works; color: m.tint; opacity: m.frost * .55 }
}
