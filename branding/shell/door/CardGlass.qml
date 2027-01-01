import QtQuick
import "skin.js" as Skin

// The first of the ways in, and the one that is used when another cannot be
// drawn: who, the password, and the keyboard under it, all of frosted glass.
Card {
    id: c
    secret: field
    readonly property real own: col.height
    readonly property real gap: 30
    readonly property real all: own + (keysH ? gap + keysH : 0)
    keysY: col.y + own + gap
    Card.Lockup { side: 230; x: Math.max(60, c.width * .09); y: (c.height - height) / 2 - 60; opacity: c.width > (c.keysH ? 1850 : 1500) ? 1 : 0 }
    Column {
        id: col
        x: (c.width - width) / 2; width: 460
        y: Math.max(40, (c.height - c.all) / 2 - (c.keysH ? 0 : 40)) + (c.open ? 0 : 40)
        opacity: c.open ? 1 : 0; visible: opacity > 0; spacing: 0
        Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 240 } }
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        Item {
            width: 132; height: 132; anchors.horizontalCenter: parent.horizontalCenter
            Glass { anchors.fill: parent; mist: c.mist; radius: 66 }
            Avatar { anchors { fill: parent; margins: 2 } source: c.door.face }
        }
        Item { width: 1; height: 16 }
        Card.Name { card: c; width: parent.width; size: 30 }
        Item { width: 1; height: 4 }
        Card.Body { visible: !c.door.typeName; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: c.door.free ? c.door.says : c.door.kind === "numbers" ? "Enter your PIN to unlock" : "Enter your password to unlock" }
        Item { width: 1; height: 22 }
        Field { id: field; visible: !c.door.free; door: c.door; mist: c.mist; width: parent.width; height: 62 }
        Round { visible: c.door.free; anchors.horizontalCenter: parent.horizontalCenter; mist: c.mist; words: "Unlock"; glyph: "unlock"; warm: true; side: 58; onClicked: c.door.submit() }
        Said { door: c.door; width: parent.width; height: text ? 30 : 0; topPadding: 8; horizontalAlignment: Text.AlignHCenter }
    }
    Card.Safe { card: c; x: 64; y: c.height - height - 44 }
    Row {
        anchors { right: parent.right; rightMargin: 64; bottom: parent.bottom; bottomMargin: 38 } spacing: 14
        Card.Session { card: c; anchors.verticalCenter: parent.verticalCenter }
        Doing { door: c.door; mist: c.mist; anchors.verticalCenter: parent.verticalCenter }
        Rectangle { width: 1; height: 26; color: Skin.muted; opacity: .5; anchors.verticalCenter: parent.verticalCenter }
        Glyph { name: "calendar"; width: 22; height: 22; anchors.verticalCenter: parent.verticalCenter }
        Card.Body { text: c.loc.toString(c.now, "ddd, d MMM yyyy"); color: Skin.text; anchors.verticalCenter: parent.verticalCenter }
        Glyph { name: "clock"; width: 22; height: 22; anchors.verticalCenter: parent.verticalCenter }
        Card.Body { text: c.time; color: Skin.text; anchors.verticalCenter: parent.verticalCenter }
    }
}
