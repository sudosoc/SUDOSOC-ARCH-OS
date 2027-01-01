import QtQuick
import "skin.js" as Skin

// One pane that comes down from the top edge: the time and the machine on its
// left half, you on its right.
Card {
    id: c
    secret: field
    keysY: pane.y + pane.height + Math.min(70, (height - pane.y - pane.height - keysH) / 2)
    Glass {
        id: pane
        mist: c.mist; radius: 30; tint: Qt.alpha(Skin.bg, .42)
        width: 1000; height: 372; x: (c.width - width) / 2; y: c.open ? 34 : -height - 30; visible: y > -height
        Behavior on y { enabled: c.door.moves; NumberAnimation { duration: 460; easing.type: Easing.OutBack; easing.overshoot: .7 } }
        Column {
            x: 48; y: 38; width: 430; spacing: 0
            Card.Head { text: c.day; font.pixelSize: 24; font.weight: Font.Medium; color: Skin.line }
            Card.Head { text: c.time; font.pixelSize: 120; lineHeight: .9; font.weight: Font.Medium }
            Item { width: 1; height: 6 }
            Rectangle { width: parent.width; height: 1; color: Skin.text; opacity: .16 }
            Item { width: 1; height: 13 }
            Row {
                spacing: 26
                Row {
                    visible: c.facts.battery !== undefined; spacing: 9
                    Glyph { width: 24; height: 24; name: c.facts.charging ? "charging" : "battery"; anchors.verticalCenter: parent.verticalCenter }
                    Card.Body { text: c.facts.battery + " %"; color: Skin.text; anchors.verticalCenter: parent.verticalCenter }
                }
                Row {
                    visible: !!c.facts.network; spacing: 9
                    Glyph { width: 24; height: 24; name: c.facts.wired ? "nodes" : c.facts.network === "Offline" ? "wifi-off" : "wifi"; anchors.verticalCenter: parent.verticalCenter }
                    Card.Body { text: c.facts.network || ""; width: Math.min(implicitWidth, 150); color: Skin.text; anchors.verticalCenter: parent.verticalCenter }
                }
                Card.Safe { card: c; scale: .9; transformOrigin: Item.Left }
            }
            Item { width: 1; height: 13 }
            Rectangle { width: parent.width; height: 1; color: Skin.text; opacity: .16 }
            Item { width: 1; height: 16 }
            Row { spacing: 10; Doing { door: c.door; mist: c.mist; side: 44 } Card.Session { card: c; side: 44 } }
        }
        Rectangle { x: 520; y: 40; width: 1; height: parent.height - 80; gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: .5; color: Skin.line } GradientStop { position: 1; color: "transparent" } } }
        Column {
            x: 560; width: 396; anchors.verticalCenter: parent.verticalCenter; spacing: 12
            Avatar { width: 124; height: 124; anchors.horizontalCenter: parent.horizontalCenter; source: c.door.face }
            Card.Name { card: c; width: parent.width; size: 27 }
            Field { id: field; visible: !c.door.free; door: c.door; mist: c.mist; width: parent.width }
            Round { visible: c.door.free; anchors.horizontalCenter: parent.horizontalCenter; mist: c.mist; words: "Unlock"; glyph: "unlock"; warm: true; side: 54; onClicked: c.door.submit() }
            Said { door: c.door; width: parent.width; horizontalAlignment: Text.AlignHCenter }
        }
    }
}
