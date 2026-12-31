import QtQuick
import "skin.js" as Skin

// The keyboard on the screen, of glass: letters, or a pad of figures for who
// signs in with figures alone. It is ours, and not one that Qt or KWin may or
// may not have: it only writes into the password box, so it works on the lock
// screen and on the login screen alike.
Item {
    id: k
    property var to                          // the field it writes into
    property var mist
    property var door
    property bool up: false
    property string kind: door ? door.kind : "letters"
    property string page: "en"
    property bool shift: false
    property bool moves: true
    property bool writing: false             // it is this keyboard that writes just now
    property bool other: false               // letters after all, asked for with the word below the pad
    readonly property bool pad: kind === "numbers" && !other
    onKindChanged: other = false
    signal hit(Item key)
    signal away()
    width: pad ? 330 : 1000; height: pad ? 540 : 372
    opacity: up ? 1 : 0; visible: opacity > .01
    scale: up ? 1 : .97
    Behavior on opacity { enabled: k.moves; NumberAnimation { duration: 200 } }
    Behavior on scale { enabled: k.moves; NumberAnimation { duration: 260; easing.type: Easing.OutBack } }

    function write(c, key) {
        if (!to || to.busy) return;
        writing = true; to.input.forceActiveFocus(); to.put(c); writing = false;
        k.hit(key); if (shift) shift = false;
    }
    function erase(key) { if (!to || to.busy) return; writing = true; to.input.forceActiveFocus(); to.back(); writing = false; k.hit(key) }
    // The key of a letter lights up. Only when it was asked for in Settings:
    // somebody who looks at the screen can read it.
    property string lit
    function flash(c) { lit = ""; lit = c.toLowerCase(); dark.restart() }
    Timer { id: dark; interval: 170; onTriggered: k.lit = "" }

    readonly property var pages: ({
        en: ["qwertyuiop", "asdfghjkl", "zxcvbnm,."],
        ar: ["ضصثقفغعهخح", "شسيبلاتنمك", "ئءرىةوزظدج"],
        sym: ["1234567890", "@#$%&*-+()", "!\"':;/?=_~"],
        more: ["[]{}<>^|\\`", "€£¥§°©®±×÷", "طذأإآؤ,.،؟"]
    })
    readonly property var under: ({ 2: "ABC", 3: "DEF", 4: "GHI", 5: "JKL", 6: "MNO", 7: "PQRS", 8: "TUV", 9: "WXYZ" })

    component Key: Item {
        id: key
        property string says
        property string glyph
        property string hint
        property string small
        property real wide: 1
        property bool on: false
        property bool warm: false
        property bool round: false
        property real size: 62
        signal hit()
        width: round ? size : size * wide + 10 * (wide - 1); height: round ? size : 74
        readonly property bool shown: says !== "" && k.lit !== "" && k.lit === says.toLowerCase()
        property real force: tap.pressed || shown ? 1 : 0
        Behavior on force { NumberAnimation { duration: key.force ? 40 : 340; easing.type: Easing.OutCubic } }
        Glass {
            anchors.fill: parent; mist: k.mist; radius: key.round ? key.size / 2 : 15
            press: Math.max(key.force, tap.containsMouse ? .16 : 0); warm: key.warm ? 1 : key.on ? .7 : key.force * .55
            tint: Qt.alpha(Skin.surface2, .30)
            scale: 1 - .09 * key.force
        }
        Column {
            anchors.centerIn: parent; visible: !key.glyph; scale: 1 - .06 * key.force
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: key.says; color: Skin.text; font.family: key.round ? Skin.head : Skin.body; font.pixelSize: key.round ? 34 : key.says.length > 1 ? 18 : 25; font.weight: key.round ? Font.Medium : Font.Normal }
            Text { visible: key.small !== ""; anchors.horizontalCenter: parent.horizontalCenter; text: key.small; color: Skin.muted; font.family: Skin.body; font.pixelSize: 11; font.letterSpacing: 1.5 }
        }
        Glyph { anchors.centerIn: parent; visible: !!key.glyph; name: key.glyph; width: 26; height: 26; color: key.warm || key.on ? "#FFFFFF" : Skin.text; scale: 1 - .06 * key.force }
        MouseArea { id: tap; property bool held: false; anchors { fill: parent; margins: -5 } hoverEnabled: true; onPressed: key.hit(); onReleased: held = false; onCanceled: held = false }
        Accessible.role: Accessible.Button; Accessible.name: hint || says
        Timer { interval: 420; running: tap.pressed && key.glyph === "erase"; onTriggered: tap.held = true }
        Timer { interval: 75; repeat: true; running: tap.pressed && tap.held; onTriggered: key.hit() }
    }
    // the tray the letters lie in
    Glass { visible: !k.pad; anchors.fill: parent; mist: k.mist; radius: 30; tint: Qt.alpha(Skin.bg, .26) }
    MouseArea { anchors.fill: parent }

    Column {
        id: board
        visible: !k.pad
        readonly property real cell: 80
        anchors.centerIn: parent; spacing: 10
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            Repeater { model: k.pad ? 0 : k.pages[k.page][0].length; Key { id: a; required property int index; size: 76; says: k.letter(0, index); onHit: k.write(says, a) } }
            Key { id: bk; size: 76; wide: 1.35; glyph: "erase"; hint: "Erase"; onHit: k.erase(bk) }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            Repeater { model: k.pad ? 0 : k.pages[k.page][1].length; Key { id: b; required property int index; size: 76; says: k.letter(1, index); onHit: k.write(says, b) } }
            Key { id: en; size: 76; wide: k.pages[k.page][1].length > 9 ? 1.35 : 1.8; glyph: "enter"; warm: true; hint: "Sign in"; onHit: { k.hit(en); if (k.to) k.to.accepted() } }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            Key { id: sh; size: 76; wide: 1.35; glyph: "caps"; hint: k.page === "sym" || k.page === "more" ? "More signs" : "Capital letters"; on: k.shift || k.page === "more"; onHit: { k.hit(sh); if (k.page === "sym") k.page = "more"; else if (k.page === "more") k.page = "sym"; else k.shift = !k.shift } }
            Repeater { model: k.pad ? 0 : k.pages[k.page][2].length; Key { id: c; required property int index; size: 76; says: k.letter(2, index); onHit: k.write(says, c) } }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            Key { id: s1; size: 76; wide: 1.8; says: k.page === "sym" || k.page === "more" ? "ABC" : "?123"; hint: "Signs and figures"; onHit: { k.hit(s1); k.shift = false; k.page = k.page === "sym" || k.page === "more" ? "en" : "sym" } }
            Key { id: s2; size: 76; wide: 1.35; glyph: "globe"; hint: "Another language"; onHit: { k.hit(s2); k.shift = false; k.page = k.page === "ar" ? "en" : "ar" } }
            Key { id: sp; size: 76; wide: 5.4; hint: "Space"; onHit: k.write(" ", sp) }
            Key { id: s3; size: 76; wide: 1.35; glyph: "keyboard"; hint: "Put the keyboard away"; onHit: k.away() }
        }
    }
    function letter(row, i) { const c = pages[page][row][i] || ""; return shift ? c.toUpperCase() : c }

    Grid {
        visible: k.pad
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top }
        columns: 3; spacing: 18
        Repeater { model: k.pad ? 9 : 0; Key { id: n; required property int index; round: true; size: 96; says: String(index + 1); small: k.under[index + 1] || " "; onHit: k.write(says, n) } }
        Key { id: ok; round: true; size: 96; glyph: "next"; warm: true; hint: "Sign in"; onHit: { k.hit(ok); if (k.to) k.to.accepted() } }
        Key { id: zero; round: true; size: 96; says: "0"; onHit: k.write("0", zero) }
        Key { id: er; round: true; size: 96; glyph: "erase"; hint: "Erase"; onHit: k.erase(er) }
    }
    // Who changed to a password with letters in it is not shut out.
    Text {
        visible: k.pad; anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 26 }
        text: "Letters"; color: lt.containsMouse ? Skin.text : Skin.muted; font.family: Skin.body; font.pixelSize: 15
        MouseArea { id: lt; anchors { fill: parent; margins: -10 } hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: k.other = true }
    }
}
