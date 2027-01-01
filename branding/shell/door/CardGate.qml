import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// Two leaves of a gate, and the slash is the gap between them. The nearer the
// password, the more light comes through; when it is right, they part.
Card {
    id: c
    secret: field
    readonly property real lean: height * .30
    property real apart: 0                   // 0 shut, 1 away
    property real glow: 0
    readonly property bool beside: pad && width > 1750      // room for the pad next to you
    readonly property bool below: keysH > 0 && !beside
    keysX: beside ? width * .885 : pad ? me.x + 215 : width / 2; keysY: beside ? (height - keysH) / 2 + 20 : height - keysH - 40
    onBeat: w => { if (w === "right") away.start(); else { glow = w === "wrong" ? 2 : 1; dim.restart() } }
    NumberAnimation { id: dim; target: c; property: "glow"; to: 0; duration: 700; easing.type: Easing.OutCubic }
    NumberAnimation { id: away; target: c; property: "apart"; to: 1; duration: 420; easing.type: Easing.InCubic }
    readonly property real gap: 2 + Math.min(14, field.text.length) * .9 + glow * 5 + (open ? 0 : 0)
    component Leaf: Item {
        id: lf
        property real side: -1
        width: c.width; height: c.height; x: side * c.apart * c.width * .7
        Shape {
            anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Qt.alpha(Skin.text, .12); strokeWidth: 1
                fillColor: Qt.alpha(Skin.bg, lf.side < 0 ? .52 : .26)
                PathMove { x: c.width / 2 + c.lean / 2 + lf.side * c.gap; y: -2 } PathLine { x: c.width / 2 - c.lean / 2 + lf.side * c.gap; y: c.height + 2 }
                PathLine { x: lf.side < 0 ? -2 : c.width + 2; y: c.height + 2 } PathLine { x: lf.side < 0 ? -2 : c.width + 2; y: -2 } PathLine { x: c.width / 2 + c.lean / 2 + lf.side * c.gap; y: -2 }
            }
        }
    }
    Repeater {                                           // the light between them
        model: 6
        Shape {
            id: beam
            required property int index
            anchors.fill: parent; opacity: [.95, .34, .20, .12, .07, .04][index] * (1 - c.apart); preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: beam.index ? Skin.line : Qt.lighter(Skin.line, 1.25); fillColor: "transparent"; strokeWidth: (beam.index ? beam.index * beam.index * 7 * (1 + c.glow * .8) : 1) + c.gap * 2
                PathMove { x: c.width / 2 + c.lean / 2; y: -40 } PathLine { x: c.width / 2 - c.lean / 2; y: c.height + 40 }
            }
        }
    }
    Leaf { side: -1 }
    Leaf { side: 1 }
    Item {
        anchors.fill: parent; opacity: 1 - c.apart
        Column {                                         // on the left leaf: the hour
            x: c.width * .07; y: (c.height - height) / 2 - (c.below ? c.keysH / 2 + 10 : 0); spacing: 0; visible: c.width > 1250
            Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
            Card.Head { text: Qt.formatTime(c.now, "hh"); font.pixelSize: c.below ? 170 : 270; height: font.pixelSize * .94; verticalAlignment: Text.AlignVCenter }
            Card.Head { text: Qt.formatTime(c.now, "mm"); font.pixelSize: c.below ? 170 : 270; height: font.pixelSize * .94; verticalAlignment: Text.AlignVCenter; color: Skin.line }
            Item { width: 1; height: 20 }
            Card.Body { text: c.day; font.pixelSize: 20; color: Skin.text }
        }
        Column {                                         // on the right one: you
            id: me
            width: 430; spacing: 12; opacity: c.open ? 1 : 0; visible: opacity > 0
            x: c.beside ? c.width * .55 : Math.min(c.width - width - 60, c.width * .62)
            y: Math.max(46, (c.height - height - (c.below ? c.keysH + 40 : 0)) / 2)
            Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 260 } }
            Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
            Avatar { width: 116; height: 116; source: c.door.face }
            Card.Name { card: c; width: parent.width; size: 40; centred: false }
            Card.Body { text: c.door.says; width: parent.width; visible: !c.door.typeName && text !== "Locked" }
            Field { id: field; visible: !c.door.free; door: c.door; mist: c.mist; width: parent.width; height: 60 }
            Round { visible: c.door.free; mist: c.mist; words: "Unlock"; glyph: "unlock"; warm: true; side: 54; onClicked: c.door.submit() }
            Said { door: c.door; width: parent.width }
            Doing { door: c.door; mist: c.mist }
            Card.Session { card: c; side: 42 }
        }
    }
}
