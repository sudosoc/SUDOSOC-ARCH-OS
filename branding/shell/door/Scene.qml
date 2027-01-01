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
    property Item under                      // the picture behind, for the glass to look through
    property bool leaving: false             // unlocked, on the way out
    // How typing is answered, and by which keyboard. Kept apart from the look:
    // it stays when another design is chosen.
    readonly property var typing: look.typing || ({})
    Binding { target: scene.door; property: "beads"; value: scene.typing.beads || "drop" }
    readonly property string echo: typing.echo || "fog"
    readonly property bool itself: (typing.board || "auto") === "auto"
    readonly property var cards: ({ glass: "Glass", panel: "Panel", orb: "Orb", people: "People", eclipse: "Eclipse", gate: "Gate", island: "Island", console: "Console" })
    readonly property var list: look.pieces || []
    signal ask(string what)
    signal changed(int at, real x, real y)

    Mist {
        id: fog
        anchors.fill: parent
        under: scene.under;
        frost: scene.leaving ? 0 : scene.open ? (scene.look.frost ?? 100) / 100 : (scene.look.dim ?? 12) / 100 * .5
        Behavior on frost { enabled: scene.door.moves; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        grey: scene.look.grey ? 1 : 0
        dim: Math.min(.9, (scene.look.dim ?? 12) / 100 + .10)
        tint: scene.shade_
    }
    readonly property color shade_: ({ red: Qt.darker(Skin.accent, 2.6), blue: "#0B1A30", black: "#000000" })[look.tint] || Skin.bg
    // The same over what is left of the picture itself.
    Rectangle {
        anchors.fill: parent; color: scene.shade_; opacity: scene.leaving ? 0 : (scene.look.dim ?? 12) / 100 * (1 - fog.frost)
    }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: parent.height * .55; visible: scene.look.shade !== false && !scene.leaving
        gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Qt.color(Skin.bg).hslLightness > .5 ? Qt.alpha(Skin.bg, .8) : "#8C000000" } }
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
            opacity: scene.leaving || scene.open && modelData.hide && !(scene.edit && scene.chosen === index) ? 0 : 1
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

    // Everything that is glass is drawn on a stage of 1080 lines, and the stage
    // is made to fit; on a small screen it is not made smaller than can be read.
    Item {
        id: stage
        readonly property real k: Math.max(.6, Math.min(scene.height / 1080, scene.width / 1920))
        width: scene.width / k; height: scene.height / k; scale: k; transformOrigin: Item.TopLeft

        // The way in. If the chosen card cannot be drawn, the first one is: it
        // is part of this file, and the screen may lose its looks but never its
        // door.
        Component { id: safe; CardGlass { door: scene.door; mist: fog } }
        Loader {
            id: hold
            anchors.fill: parent
            opacity: scene.leaving ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: 260 } }
            enabled: !scene.edit
            readonly property string wanted: scene.cards[scene.look.card] || "Glass"
            Component.onCompleted: fill()
            onWantedChanged: fill()
            function fill() {
                if (wanted !== "Glass") setSource("Card" + wanted + ".qml", { door: scene.door, mist: fog });
                else { source = ""; sourceComponent = safe }
            }
            onStatusChanged: if (status === Loader.Error) { console.warn("sudosoc-door: the card " + wanted + " did not load"); source = ""; sourceComponent = safe }
            onLoaded: {
                item.open = Qt.binding(() => scene.open);
                item.now = Qt.binding(() => scene.now);
                item.facts = Qt.binding(() => scene.facts);
                item.pad = Qt.binding(() => keys.up && keys.pad);
                item.keysW = Qt.binding(() => keys.up ? keys.width : 0);
                item.keysH = Qt.binding(() => keys.up ? keys.height : 0);
            }
        }
        Board {
            id: keys
            to: scene.secret; door: scene.door; mist: fog; moves: scene.door.moves
            up: scene.keyboard && scene.open && !scene.door.free && !scene.leaving
            x: Math.max(10, Math.min(stage.width - width - 10, (hold.item ? hold.item.keysX : stage.width / 2) - width / 2))
            y: Math.max(0, Math.min(stage.height - height - 16, hold.item ? hold.item.keysY : stage.height))
            onAway: scene.keyboard = false
            onHit: key => {
                scene.door.touched();
                if (scene.echo === "off") return;
                const p = key.mapToItem(stage, key.width / 2, key.height / 2);
                fog.wave(p.x / stage.width, p.y / stage.height, 1);
            }
        }
    }

    // The keyboard comes by itself, unless that was turned off.
    property bool keyboard: false
    function offer() { keyboard = open && itself }
    onOpenChanged: offer()
    onItselfChanged: offer()
    Component.onCompleted: offer()

    Connections {
        target: scene.door
        function onBeat(w) {
            if (hold.item && scene.echo !== "off") hold.item.beat(w);
            if (w === "wrong") fog.wave(.5, .45, 1.7, 1500);
            else if (w === "right") fog.wave(.5, .45, 1.5, 900);
            else if (keys.writing || scene.echo === "off") return;     // the key itself answers
            else {
                // Always from the same place, and never twice as strong as before:
                // it tells you that it was typed, and nobody what.
                fog.wave(.5, .42, (w === "more" ? 1 : -.8) * (.85 + Math.random() * .3));
                if (scene.echo === "key" && w === "more" && scene.secret) keys.flash(scene.secret.text.slice(-1));
            }
        }
    }
}
