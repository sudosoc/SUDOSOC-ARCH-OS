import QtQuick
import "skin.js" as Skin

// One letter of the password, as it arrives. Which letter it was, nobody can
// tell from it: what differs from one to the next is chosen by chance.
Item {
    id: b
    required property int index
    property string mark
    property string family
    property real dot: 10
    property string kind: "drop"
    property bool moves: true
    property int total: 0
    property real at: moves ? 0 : 1          // from 0, when it was typed, to 1
    readonly property bool last: index === total - 1
    property real chance: .5
    Component.onCompleted: chance = Math.random()
    width: mark ? star.implicitWidth : kind === "slash" || kind === "bars" ? dot * .7 : dot; height: dot
    NumberAnimation on at { from: 0; to: 1; duration: ({ drop: 230, fall: 380, spark: 420, slash: 260, bars: 320, decode: 380, ring: 360, wave: 340 })[b.kind] || 230; running: b.moves }

    Text { id: star; visible: !!b.mark; anchors.centerIn: parent; text: b.mark; color: Skin.text; font.family: b.family; font.pixelSize: 20 }
    Loader {
        active: !b.mark; anchors.fill: parent
        sourceComponent: ({ fall: fall, spark: spark, slash: slash, bars: bars, decode: decode, ring: ring, wave: wave })[b.kind] || drop
    }
    component Dot: Rectangle { width: b.dot; height: b.dot; radius: width / 2; color: Skin.text }
    function back(t) { return 1 + 2.7 * Math.pow(t - 1, 3) + 1.7 * Math.pow(t - 1, 2) }
    Component { id: drop; Item { Dot { scale: 2.1 - 1.1 * b.back(b.at) } } }
    Component { id: fall; Item { Dot { y: { const t = b.at; return -26 * (t < .55 ? 1 - Math.pow(t / .55, 2) : Math.sin((t - .55) / .45 * Math.PI) * .28) } opacity: Math.min(1, b.at * 5) } } }
    Component {
        id: spark
        Item {
            Repeater { model: 6; Rectangle { required property int index; visible: b.at < 1; readonly property real a: index * Math.PI / 3 + .4; x: b.dot / 2 - 1.5 + Math.cos(a) * 20 * b.at; y: b.dot / 2 - 1.5 + Math.sin(a) * 20 * b.at; width: 3; height: 3; radius: 1.5; color: Skin.line; opacity: 1 - b.at } }
            Dot { color: Qt.tint(Skin.text, Qt.alpha(Skin.line, 1 - b.at)); scale: .5 + .5 * b.at }
        }
    }
    Component { id: slash; Item { Rectangle { anchors.verticalCenter: parent.verticalCenter; x: 1; width: 4; height: 22 * b.at; color: b.last ? Skin.line : Skin.text; transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.34, 0, 3.7, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } Behavior on color { ColorAnimation { duration: 300 } } } } }
    Component { id: bars; Item { Rectangle { anchors.centerIn: parent; width: 4; radius: 2; height: 8 + (30 * Math.sin(b.at * Math.PI)) + 12 * b.chance * b.at; color: Skin.text } } }
    Component {
        id: decode
        Item {
            Dot { visible: b.at > .8; scale: .6 + 2 * (b.at - .8) }
            Text { visible: b.at <= .8; anchors.centerIn: parent; text: "#%$&?*+=<>"[Math.floor((b.at * 7 + b.chance) * 10) % 10]; color: Skin.line; font.family: "JetBrains Mono"; font.pixelSize: 20 }
        }
    }
    Component { id: ring; Item { Rectangle { anchors.centerIn: parent; width: b.dot * (3.4 - 2.4 * b.at); height: width; radius: width / 2; color: "transparent"; border { width: 2; color: Skin.line } opacity: 1 - b.at } Dot { scale: b.back(Math.max(0, b.at * 1.6 - .6)) } } }
    // Everyone before it makes way.
    Component { id: wave; Item { Dot { id: wd; opacity: b.at; property int seen: b.total; onSeenChanged: if (b.moves) hop.restart(); SequentialAnimation { id: hop; PauseAnimation { duration: Math.max(0, (b.total - b.index - 1)) * 28 } NumberAnimation { target: wd; property: "y"; to: -9; duration: 90; easing.type: Easing.OutCubic } NumberAnimation { target: wd; property: "y"; to: 0; duration: 190; easing.type: Easing.OutBounce } } } } }
}
