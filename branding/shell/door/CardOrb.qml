import QtQuick
import "skin.js" as Skin

// Words and the password at the left; at the right a ball of light with the mark
// in it, and rings around it. The rings answer to what is typed: each letter
// sends one outwards. For a PIN the ball makes room, and the pad stands there.
Card {
    id: c
    secret: field
    readonly property bool narrow: width < 1500
    keysX: pad ? width * .73 : narrow ? width / 2 : width * .5
    keysY: pad ? (height - keysH) / 2 + 18 : height - keysH - 40
    onBeat: w => { if (w === "more" || w === "less") orb.ring(w === "more" ? 1 : -1); else if (w === "wrong" || w === "right") orb.ring(w === "right" ? 2.4 : 1.8) }
    Column {
        id: left
        x: Math.max(70, c.width * .1); width: 480; spacing: 0
        y: Math.max(56, (c.height - (c.pad ? 0 : c.keysH ? c.keysH + 40 : 0) - height) / 2) + (c.open ? 0 : 30)
        opacity: c.open ? 1 : 0; visible: opacity > 0
        Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 260 } }
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        Image { source: "images/lockup.svg"; sourceSize.height: 38; visible: !(c.keysH && !c.pad) }
        Item { width: 1; height: c.keysH && !c.pad ? 0 : 54 }
        Card.Head { width: parent.width; text: { const h = c.now.getHours(); return h < 5 ? "Still up?" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening" } font.pixelSize: 54; font.weight: Font.Medium }
        Item { width: 1; height: 28 }
        Item {
            width: parent.width; height: 62
            Card.Name { card: c; visible: c.door.typeName; anchors.fill: parent }
            Glass { visible: !c.door.typeName; anchors.fill: parent; mist: c.mist; radius: 18 }
            Avatar { visible: !c.door.typeName; x: 6; y: 5; width: 52; height: 52; source: c.door.face }
            Card.Head { visible: !c.door.typeName; x: 70; width: parent.width - 130; anchors.verticalCenter: parent.verticalCenter; text: c.door.name; font.pixelSize: 20 }
            Glyph { visible: !c.door.typeName && c.door.people.length > 1; anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter } width: 20; height: 20; name: "switch" }
            MouseArea { anchors.fill: parent; enabled: c.door.people.length > 1; cursorShape: Qt.PointingHandCursor; onClicked: c.door.choose((c.door.who + 1) % c.door.people.length) }
        }
        Item { width: 1; height: 14 }
        Field { id: field; visible: !c.door.free; door: c.door; mist: c.mist; width: parent.width; height: 62 }
        Said { door: c.door; width: parent.width; topPadding: 6; height: 30 }
        Round { mist: c.mist; words: "Unlock"; warm: true; side: 58; width: parent.width; onClicked: c.door.submit() }
        Item { width: 1; height: 20 }
        Row { spacing: 10; Doing { door: c.door; mist: c.mist } Card.Session { card: c; side: 46 } }
    }
    Item {
        id: orb
        width: 300; height: 300; x: c.width * .73 - width / 2; y: (c.height - height) / 2
        scale: c.keysH ? c.pad ? 2.3 : .74 : 1; opacity: c.narrow || !c.open ? 0 : 1
        transform: Translate { y: c.keysH && !c.pad ? -c.keysH / 2 - 10 : 0; Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 480; easing.type: Easing.OutCubic } } }
        Behavior on scale { enabled: c.door.moves; NumberAnimation { duration: 560; easing.type: Easing.OutCubic } }
        Behavior on opacity { enabled: c.door.moves; NumberAnimation { duration: 400 } }
        property real beat: 0
        NumberAnimation { id: throb; target: orb; property: "beat"; from: 1; to: 0; duration: 620; easing.type: Easing.OutCubic }
        property int turn: 0
        function ring(f) { throb.restart(); rings.itemAt(turn = (turn + 1) % 4).go(f) }
        Repeater {                                       // the rings that are always there
            model: 4
            Rectangle {
                required property int index
                anchors.centerIn: parent; width: 300 + (index + 1) * 128 + orb.beat * 18 * (index + 1); height: width; radius: width / 2
                color: Qt.alpha([Skin.blue, Skin.accent, Skin.blue, Skin.accent][index], [.20, .13, .09, .05][index] + orb.beat * .05)
                border.color: Qt.alpha(Skin.text, .05 + orb.beat * .08); z: -index
            }
        }
        Repeater {                                       // and those that are sent out
            id: rings
            model: 4
            Rectangle {
                id: one
                property real age: 1
                property real force: 1
                function go(f) { force = f; run.restart() }
                anchors.centerIn: parent; width: force < 0 ? 860 - age * 560 : 300 + age * 760; height: width; radius: width / 2
                color: "transparent"; border.color: Skin.line; border.width: 3 * Math.abs(force); opacity: (1 - age) * .8; visible: age < 1
                NumberAnimation { id: run; target: one; property: "age"; from: 0; to: 1; duration: 950; easing.type: Easing.OutCubic }
            }
        }
        Rectangle {                                      // the ball
            anchors.fill: parent; radius: 150; opacity: c.pad && c.keysH ? .25 : 1
            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Qt.lighter("#16305A", 1.5) } GradientStop { position: .55; color: Qt.darker(Skin.accent, 1.5) } GradientStop { position: 1; color: Skin.line } }
            scale: 1 + orb.beat * .05
        }
        Glass { anchors.fill: parent; mist: c.mist; radius: 150; opacity: .5; press: orb.beat * .8; scale: 1 + orb.beat * .05; visible: !(c.pad && c.keysH) }
        Image { anchors.centerIn: parent; anchors.verticalCenterOffset: -4; source: "images/mark.svg"; sourceSize: Qt.size(340, 340); width: 170; height: 170; scale: 1 + orb.beat * .08; visible: !(c.pad && c.keysH) }
    }
    Column {
        visible: c.width > 1300; anchors { right: parent.right; rightMargin: 60; top: parent.top; topMargin: 44 } spacing: 2
        Card.Head { anchors.right: parent.right; text: c.time; font.pixelSize: 40; font.weight: Font.Medium }
        Card.Body { anchors.right: parent.right; text: c.day }
    }
}
