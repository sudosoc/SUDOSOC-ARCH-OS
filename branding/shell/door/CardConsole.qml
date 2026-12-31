import QtQuick
import "skin.js" as Skin

// A console that asks who is there. Its lines are the machine's own.
Card {
    id: c
    secret: field
    readonly property string mono: "JetBrains Mono"
    keysY: box.y + box.height + 26
    component Line: Text { color: Skin.text; font.family: c.mono; font.pixelSize: 19; textFormat: Text.PlainText }
    property int beats: 0
    onBeat: w => { if (w === "more") beats++ }
    Glass {
        id: box
        mist: c.mist; radius: 20; tint: Qt.alpha("#050608", .72)
        width: 920; height: col.height + 100; x: (c.width - width) / 2
        y: Math.max(36, (c.height - height - (c.keysH ? c.keysH + 26 : 0)) / 2)
        opacity: c.open ? 1 : 0; visible: opacity > 0; press: 0
        Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 140 } }
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
        Row { x: 24; y: 18; spacing: 9; Repeater { model: [Skin.line, Skin.muted, Skin.border]; Rectangle { required property var modelData; width: 13; height: 13; radius: 7; color: modelData } } }
        Line { anchors.horizontalCenter: parent.horizontalCenter; y: 14; text: "tty1 - " + c.door.host; font.pixelSize: 14; color: "#8F939B" }
        Rectangle { y: 46; width: parent.width; height: 1; color: "#FFFFFF"; opacity: .08 }
        Column {
            id: col
            x: 34; y: 66; width: parent.width - 68; spacing: 7
            Line { text: "SUDOSOC ARCH OS"; color: "#E6E2DA" }
            Line { text: "[ ok ] " + (c.facts.mode === "lab" ? "lab mode, private networks get in" : "locked, nothing gets in"); color: c.facts.mode === "lab" ? Skin.warning : Skin.success; font.pixelSize: 16 }
            Line { visible: !!c.facts.up; text: "[ -- ] up " + c.facts.up + (c.facts.network ? ", network " + c.facts.network : "") + (c.facts.battery !== undefined ? ", battery " + c.facts.battery + " %" : ""); color: "#8F939B"; font.pixelSize: 16 }
            Line { text: "[ -- ] " + c.loc.toString(c.now, "ddd d MMM yyyy  hh:mm:ss"); color: "#8F939B"; font.pixelSize: 16 }
            Item { width: 1; height: 10 }
            Row {
                Line { text: c.door.host + " login: "; color: "#8F939B" }
                Line { visible: !c.door.typeName; text: c.door.login || c.door.name; color: "#E6E2DA" }
                Card.Name { card: c; visible: c.door.typeName; width: 380 }
            }
            Row {
                visible: !c.door.free
                Line { text: "Password: "; color: "#8F939B" }
                Field { id: field; door: c.door; bare: true; mark: "*"; family: c.mono; placeholder: ""; width: col.width - 150; height: 26 }
            }
            Line { visible: text !== ""; text: c.door.note ? "sudosoc: " + c.door.note : c.door.free ? c.door.says : ""; color: c.door.bad ? Skin.error : Skin.warning; font.pixelSize: 16 }
            // It works on something with every letter, and never says on what.
            Line { text: { const w = "0123456789abcdef"; let o = "", x = c.beats * 7919 + 13; for (let i = 0; i < 58; ++i) { x = (x * 1103515245 + 12345) % 2147483648; o += w[Math.floor(x / 65536) % 16] } return o } color: Skin.line; opacity: .5; font.pixelSize: 14 }
            Item { width: 1; height: 6 }
            Row { spacing: 10; Doing { door: c.door; mist: c.mist; side: 42 } Card.Session { card: c; side: 42 } }
        }
    }
}
