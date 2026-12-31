import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// There is no box. The password goes round a dark planet: each letter is a
// spark on its ring, and the ring glows brighter with every one.
Card {
    id: c
    secret: field
    readonly property bool small: keysH > 0
    readonly property real side: small ? pad ? 380 : 430 : 620
    readonly property real all: side + (small ? keysH + 56 : 0)
    keysY: ring.y + side + 56
    onBeat: w => { if (w === "wrong") { ring.sour = 1; sour.restart() } else { ring.glow = 1; glow.restart() } }
    Item {
        id: ring
        property real glow: 0
        property real sour: 0
        property real full: Math.min(1, field.text.length / 12)
        width: c.side; height: c.side; x: (c.width - width) / 2; y: Math.max(26, Math.min((c.height - c.all) / 2, c.small ? c.height - c.all - 104 : c.height))
        scale: c.open ? 1 : .94
        Behavior on scale { enabled: c.door.moves; NumberAnimation { duration: 620; easing.type: Easing.OutCubic } }
        Behavior on width { enabled: c.door.moves; NumberAnimation { duration: 460; easing.type: Easing.OutCubic } }
        Behavior on height { enabled: c.door.moves; NumberAnimation { duration: 460; easing.type: Easing.OutCubic } }
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 460; easing.type: Easing.OutCubic } }
        Behavior on full { NumberAnimation { duration: 260 } }
        NumberAnimation { id: glow; target: ring; property: "glow"; to: 0; duration: 620; easing.type: Easing.OutCubic }
        NumberAnimation { id: sour; target: ring; property: "sour"; to: 0; duration: 900 }
        Repeater {                                       // the light around it
            model: 7
            Rectangle {
                required property int index
                anchors.centerIn: parent; width: parent.width + 6 + index * (9 + ring.glow * 7 + ring.full * 4); height: width; radius: width / 2
                color: "transparent"; border.width: 5 + index * 3; border.color: Skin.line; opacity: [.55, .30, .18, .11, .07, .04, .02][index] * (.5 + ring.full * .8 + ring.glow * .7 + ring.sour)
            }
        }
        Rectangle { anchors.fill: parent; radius: width / 2; color: "#050608"; opacity: .92 }
        Glass { anchors.fill: parent; mist: c.mist; radius: width / 2; opacity: day ? .14 : .34; press: ring.glow * .25; warm: ring.sour * .6 }
        Rectangle { anchors.fill: parent; radius: width / 2; color: "transparent"; border.width: 2; border.color: Skin.line; opacity: .5 + ring.glow * .5 }
        Repeater {                                       // the sparks
            model: field.beads
            Item {
                id: spark
                required property int index
                readonly property int all: Math.max(12, field.text.length)
                anchors.fill: parent; rotation: index * 360 / all
                Behavior on rotation { NumberAnimation { duration: 240 } }
                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: -9; width: 18; height: 18; radius: 9; color: Skin.line; opacity: .45 }
                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: -5; width: 10; height: 10; radius: 5; color: "#FFFFFF" }
                scale: 1; NumberAnimation on scale { from: 1.16; to: 1; duration: 300; easing.type: Easing.OutBack }
            }
        }
        Column {
            anchors.centerIn: parent; width: parent.width * .74; spacing: c.small ? 4 : 8
            Avatar { width: c.small ? 92 : 128; height: width; anchors.horizontalCenter: parent.horizontalCenter; source: c.door.face; visible: c.open && !c.door.typeName }
            Card.Head { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: c.time; font.pixelSize: c.small ? 82 : 138; lineHeight: .88; font.weight: Font.Medium; color: "#F4F1EA" }
            Card.Body { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: c.day; color: "#B9BDC4"; font.pixelSize: c.small ? 16 : 20 }
            Card.Name { ink: "#F4F1EA"; visible: c.open; card: c; width: parent.width; size: c.small ? 20 : 25 }
            Said { door: c.door; width: parent.width; horizontalAlignment: Text.AlignHCenter; visible: text !== "" }
            Card.Body { visible: c.open && !c.door.note && !c.door.typeName; width: parent.width; horizontalAlignment: Text.AlignHCenter; font.pixelSize: 14; color: "#8F939B"; text: c.door.free ? c.door.says : field.text.length ? "Enter to unlock" : "Type your password" }
        }
        MouseArea { anchors.fill: parent; z: -1; onClicked: field.input.forceActiveFocus() }
        // It holds what is typed and draws nothing: the ring does that.
        Field { id: field; door: c.door; bare: true; opacity: 0; width: 300; height: 40; anchors.centerIn: parent; enabled: true; z: -2 }
    }
    Doing { opacity: c.open ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 200 } } door: c.door; mist: c.mist; anchors { right: parent.right; rightMargin: 44; bottom: parent.bottom; bottomMargin: 40 } }
    Row { spacing: 14; x: 48; y: c.height - 78; Card.Safe { card: c; anchors.verticalCenter: parent.verticalCenter } Card.Session { card: c; anchors.verticalCenter: parent.verticalCenter } }
}
