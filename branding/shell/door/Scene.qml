import QtQuick
import "skin.js" as Skin
import "first.js" as First

// Everything on the lock screen and the login screen but the picture behind it.
// How it looks is "look", which Settings writes; who is there and what is typed
// is "door", which the two screens bring. Settings shows this same file, with
// edit on, so what is arranged there is what will be seen.
Item {
    id: scene
    property var look: First.LOOK
    required property var door
    property bool open: true
    property bool edit: false
    property date now: new Date()
    property var facts: ({})
    property int chosen: -1
    readonly property var secret: hold.item ? hold.item.secret : null
    readonly property var list: look.pieces || []
    signal ask(string what)
    signal changed(int at, real x, real y)

    Rectangle {
        anchors.fill: parent
        color: ({ red: Qt.darker(Skin.accent, 2.6), blue: "#0B1A30", black: "#000000" })[scene.look.tint] || Skin.bg
        opacity: Math.min(.92, (scene.look.dim ?? 12) / 100 + (scene.open && !scene.edit ? .22 : 0))
        Behavior on opacity { enabled: scene.door.moves; NumberAnimation { duration: 260 } }
    }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: parent.height * .55; visible: scene.look.shade !== false
        gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: "#8C000000" } }
    }

    Repeater {
        model: scene.list
        Item {
            id: spot
            required property var modelData
            required property int index
            width: piece.implicitWidth; height: piece.implicitHeight
            readonly property real wx: scene.width - width - 2 * pad
            readonly property real wy: scene.height - height - 2 * pad
            readonly property real pad: scene.height * .035
            property real px: modelData.x
            property real py: modelData.y
            x: pad + wx * px; y: pad + wy * py
            // Out of the way of the password when both want the same place.
            opacity: !scene.edit && scene.open && modelData.hide ? 0 : 1
            Behavior on opacity { enabled: scene.door.moves; NumberAnimation { duration: 180 } }
            Piece { id: piece; w: spot.modelData; now: scene.now; facts: scene.facts; unit: scene.height / 1080; edit: scene.edit; onAsk: what => scene.ask(what) }
            Rectangle { anchors { fill: parent; margins: -8 } visible: scene.edit && (scene.chosen === spot.index || grip.containsMouse); color: "transparent"; border.color: Skin.line; border.width: scene.chosen === spot.index ? 2 : 1 }
            MouseArea {
                id: grip
                property point from
                enabled: scene.edit; visible: enabled
                anchors { fill: parent; margins: -8 } hoverEnabled: true; cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                onPressed: m => { scene.chosen = spot.index; from = Qt.point(m.x, m.y) }
                onPositionChanged: m => {
                    if (!pressed) return;
                    const at = v => { v = Math.max(0, Math.min(1, v)); for (const s of [0, .5, 1]) if (Math.abs(v - s) < .018) return s; return v };
                    if (spot.wx > 0) spot.px = at((spot.x + m.x - from.x - spot.pad) / spot.wx);
                    if (spot.wy > 0) spot.py = at((spot.y + m.y - from.y - spot.pad) / spot.wy);
                }
                onReleased: scene.changed(spot.index, spot.px, spot.py)
            }
            // The lines it falls on while it is moved.
            Rectangle { parent: scene; visible: grip.pressed && spot.px === .5; x: scene.width / 2; width: 1; height: scene.height; color: Skin.line; opacity: .7 }
            Rectangle { parent: scene; visible: grip.pressed && spot.py === .5; y: scene.height / 2; height: 1; width: scene.width; color: Skin.line; opacity: .7 }
        }
    }

    // The way in. If the chosen card cannot be drawn, the first one is: it is
    // part of this file, and the screen may lose its looks but never its door.
    Component { id: safe; CardBlade { door: scene.door; open: scene.open; room: keys.room } }
    Loader {
        id: hold
        anchors.fill: parent
        opacity: scene.edit ? .9 : 1
        enabled: !scene.edit
        readonly property string wanted: ({ centre: "Centre", split: "Split", corner: "Corner", strip: "Strip", console: "Console", bare: "Bare" })[scene.look.card] || ""
        Component.onCompleted: fill()
        onWantedChanged: fill()
        function fill() {
            if (wanted) setSource("Card" + wanted + ".qml", { door: scene.door });
            else { source = ""; sourceComponent = safe }
        }
        onStatusChanged: if (status === Loader.Error) { console.warn("sudosoc-door: the card " + wanted + " did not load"); source = ""; sourceComponent = safe }
        onLoaded: if (wanted && sourceComponent !== safe) { item.open = Qt.binding(() => scene.open); item.room = Qt.binding(() => keys.room) }
    }
    Keys_ { id: keys; to: scene.secret; onTyped: scene.door.touched() }
    property alias keyboard: keys.up
}
