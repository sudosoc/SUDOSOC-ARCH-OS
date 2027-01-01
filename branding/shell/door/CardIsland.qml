import QtQuick
import "skin.js" as Skin

// The picture, and one drop of glass. Untouched it is the clock; touched, it
// grows into the way in.
Card {
    id: c
    secret: field
    readonly property bool wide: open
    keysY: drop.y + drop.height + 34
    readonly property real tall: door.note ? 142 : 104
    Glass {
        id: drop
        mist: c.mist; tint: Qt.alpha(Skin.bg, .40); radius: c.wide ? 38 : 36
        width: c.wide ? 780 : 330; height: c.wide ? c.tall : 72; x: (c.width - width) / 2
        y: c.keysH ? Math.max(40, (c.height - c.tall - 34 - c.keysH) / 2) : c.height - height - 72
        press: pulse.value * .3
        Behavior on width { enabled: c.door.moves; NumberAnimation { duration: 460; easing.type: Easing.OutBack; easing.overshoot: .9 } }
        Behavior on height { enabled: c.door.moves; NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 520; easing.type: Easing.OutCubic } }
        QtObject { id: pulse; property real value: 0 }
        NumberAnimation { id: fall; target: pulse; property: "value"; from: 1; to: 0; duration: 420 }
        clip: true
        Row {
            visible: opacity > 0; opacity: c.wide ? 0 : 1; anchors.centerIn: parent; spacing: 18
            Glyph { name: "lock"; width: 26; height: 26; anchors.verticalCenter: parent.verticalCenter }
            Card.Head { text: c.time; font.pixelSize: 32; anchors.verticalCenter: parent.verticalCenter }
            Card.Body { text: c.loc.toString(c.now, "ddd d MMM"); color: Skin.text; anchors.verticalCenter: parent.verticalCenter }
        }
        Item {
            anchors.fill: parent; opacity: c.wide ? 1 : 0; visible: opacity > 0
            Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 260 } }
            Avatar { x: 16; y: 14; width: 76; height: 76; source: c.door.face }
            Card.Name { card: c; visible: c.door.typeName; x: 104; y: 22; width: 220 }
            Column { visible: !c.door.typeName; x: 108; width: 210; y: 27; Card.Head { width: parent.width; text: c.door.name; font.pixelSize: 20 } Card.Body { text: c.time + "  ·  " + c.loc.toString(c.now, "ddd d"); font.pixelSize: 14 } }
            Field { id: field; visible: !c.door.free; door: c.door; mist: c.mist; radius: 28; lock: false; x: 334; y: 24; width: 424; height: 56 }
            Round { visible: c.door.free; x: 580; y: 26; mist: c.mist; words: "Unlock"; warm: true; side: 52; onClicked: c.door.submit() }
            Said { door: c.door; x: 334; y: 98; width: 424; horizontalAlignment: Text.AlignHCenter }
        }
    }
    onBeat: w => fall.restart()
    Row { anchors { right: parent.right; rightMargin: 40; bottom: parent.bottom; bottomMargin: 40 } spacing: 10; opacity: c.open ? 1 : 0; Card.Session { card: c; side: 46 } Doing { door: c.door; mist: c.mist } }
}
