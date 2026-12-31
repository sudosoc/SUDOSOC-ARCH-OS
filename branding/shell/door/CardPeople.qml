import QtQuick
import "skin.js" as Skin

// Everyone in a row. The world loses its colour, and only who is chosen has it.
Card {
    id: c
    secret: field
    readonly property var all: door.people.length ? door.people : [{ name: door.name, face: door.face }]
    readonly property real own: 330
    readonly property real top_: Math.max(60, (height - own - (keysH ? keysH + 24 : 0)) / 2 - (keysH ? 0 : 60))
    keysY: top_ + own + 24
    Item {
        width: c.width; height: c.own; y: c.top_ + (c.open ? 0 : 36); opacity: c.open ? 1 : 0; visible: opacity > 0
        Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 260 } }
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        Row {
            id: row
            spacing: 34
            // The chosen one stands in the middle, and the row moves for that.
            x: c.width / 2 - 85 - c.door.who * 204
            Behavior on x { enabled: c.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
            Repeater {
                model: c.door.typeName ? 0 : c.all.length
                Item {
                    id: one
                    required property int index
                    readonly property var p: c.all[index] || ({})
                    readonly property bool on: index === c.door.who
                    width: 170; height: 216
                    opacity: on ? 1 : near.containsMouse ? .8 : .4; scale: on ? 1 : .8
                    Behavior on opacity { NumberAnimation { duration: 260 } }
                    Behavior on scale { enabled: c.door.moves; NumberAnimation { duration: 320; easing.type: Easing.OutBack } }
                    Glass { width: 170; height: 170; mist: c.mist; radius: 85; warm: one.on ? .5 : 0 }
                    Avatar { x: 4; y: 4; width: 162; height: 162; source: one.p.face || "" }
                    Card.Head { y: 180; width: one.on ? 420 : parent.width; anchors.horizontalCenter: parent.horizontalCenter; horizontalAlignment: Text.AlignHCenter; text: one.p.name || ""; font.pixelSize: 24 }
                    MouseArea { id: near; anchors.fill: parent; hoverEnabled: true; enabled: !one.on; cursorShape: Qt.PointingHandCursor; onClicked: c.door.choose(one.index) }
                }
            }
        }
        Card.Name { card: c; visible: c.door.typeName; width: 420; x: (c.width - width) / 2; y: 160 }
        Field { id: field; visible: !c.door.free; door: c.door; mist: c.mist; lock: false; centred: true; eye: false; radius: 26; width: 420; height: 52; x: (c.width - width) / 2; y: 238 }
        Round { visible: c.door.free; x: (c.width - width) / 2; y: 236; mist: c.mist; words: "Unlock"; warm: true; side: 52; onClicked: c.door.submit() }
        Said { door: c.door; width: c.width; y: 300; horizontalAlignment: Text.AlignHCenter }
    }
    Doing { visible: !c.keysH; door: c.door; mist: c.mist; named: true; side: 58; anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 96 } }
    Row {
        anchors { right: parent.right; rightMargin: 36; top: parent.top; topMargin: 28 } spacing: 12
        Card.Body { text: c.loc.toString(c.now, "ddd d MMMM"); color: Skin.text }
        Card.Body { text: c.time; color: Skin.text; font.weight: Font.DemiBold }
    }
    Card.Session { card: c; x: 36; anchors { bottom: parent.bottom; bottomMargin: 34 } }
    Doing { visible: c.keysH > 0; door: c.door; mist: c.mist; anchors { right: parent.right; rightMargin: 36; bottom: parent.bottom; bottomMargin: 34 } }
}
