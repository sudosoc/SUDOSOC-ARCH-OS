import QtQuick
import "skin.js" as Skin

// The keyboard on the screen. Ours, and not one that Qt or KWin may or may not
// have: it only writes into the password box, so it works on the lock screen
// and the login screen alike, whatever is installed.
Item {
    id: k
    property var to                         // the field it writes into
    property bool up: false
    property string page: "en"
    property bool shift: false
    readonly property real room: up ? height : 0
    signal typed()
    height: Math.min(330, parent.height * .36)
    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: up ? 0 : -height - 8 }
    visible: anchors.bottomMargin > -height
    Behavior on anchors.bottomMargin { NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }

    readonly property var pages: ({
        en: ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"],
        ar: ["1234567890", "ضصثقفغعهخحجد", "شسيبلاتنمكط", "ئءؤرﻻىةوزظذ"],
        sym: ["1234567890", "!@#$%^&*()", "-_=+[]{}\\|", ";:'\",.<>/?`~"]
    })
    function write(c) { if (to) { to.input.forceActiveFocus(); to.put(c === "ﻻ" ? "لا" : c); typed() } if (shift) shift = false }

    Rectangle { anchors.fill: parent; color: Skin.bg; opacity: .96 }
    Rectangle { width: parent.width; height: 2; color: Skin.line }
    MouseArea { anchors.fill: parent }

    component Key: Item {
        id: key
        property string says
        property string glyph
        property string hint
        property real wide: 1
        property bool on: false
        signal hit()
        width: (board.cell + board.gap) * wide - board.gap; height: board.tall
        Rectangle {
            anchors.fill: parent; color: tap.pressed ? Skin.accent : key.on || tap.containsMouse ? Skin.deep : Skin.surface2
            border.color: tap.containsMouse || key.on ? Skin.line : Skin.border
        }
        Text { anchors.centerIn: parent; visible: !key.glyph; text: key.says; color: tap.pressed ? "#FFFFFF" : key.on || tap.containsMouse ? Skin.seltext : Skin.text; font.family: Skin.body; font.pixelSize: Math.min(22, key.height * .42) }
        Glyph { anchors.centerIn: parent; visible: !!key.glyph; name: key.glyph; width: 22; height: 22; color: key.on || tap.containsMouse ? Skin.seltext : Skin.text }
        MouseArea { id: tap; property bool held: false; anchors.fill: parent; hoverEnabled: true; onPressed: key.hit() }
        Accessible.role: Accessible.Button; Accessible.name: hint || says
        Hint { text: key.hint; visible: key.hint !== "" && tap.containsMouse }
        Timer { interval: 90; repeat: true; running: tap.pressed && tap.held && key.glyph === "left"; onTriggered: key.hit() }
        Timer { interval: 450; running: tap.pressed; onTriggered: tap.held = true }
        Connections { target: tap; function onReleased() { tap.held = false } }
    }
    Column {
        id: board
        readonly property real gap: 7
        readonly property real cell: Math.min(74, (k.width - 60) / 13 - gap)
        readonly property real tall: (k.height - 26) / 5 - gap
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 16 }
        spacing: gap
        Repeater {
            model: k.pages[k.page]
            Row {
                required property string modelData
                required property int index
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: board.gap
                Key { visible: parent.index === 3 && k.page === "en"; wide: 1.5; glyph: "caps"; hint: "Capital letters"; on: k.shift; onHit: k.shift = !k.shift }
                Repeater {
                    model: Array.from(parent.modelData)
                    Key { required property string modelData; says: k.shift ? modelData.toUpperCase() : modelData; onHit: k.write(says) }
                }
                Key { visible: parent.index === 3; wide: 1.5; glyph: "left"; hint: "Erase"; onHit: { if (k.to) { k.to.back(); k.typed() } } }
            }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; spacing: board.gap
            Key { wide: 1.4; says: k.page === "sym" ? "abc" : "#+="; hint: "Signs"; onHit: k.page = k.page === "sym" ? "en" : "sym" }
            Key { wide: 1.4; says: k.page === "ar" ? "EN" : "ع"; hint: "Another language"; onHit: { k.shift = false; k.page = k.page === "ar" ? "en" : "ar" } }
            Key { wide: 5; says: ""; hint: "Space"; onHit: k.write(" ") }
            Key { wide: 1.6; glyph: "next"; hint: "Sign in"; onHit: if (k.to) k.to.accepted() }
            Key { wide: 1.4; glyph: "down"; hint: "Put the keyboard away"; onHit: k.up = false }
        }
    }
}
