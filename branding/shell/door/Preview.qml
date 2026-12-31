import QtQuick

// The lock screen as Settings shows it: the same scene, with nothing behind the
// door and everything free to be moved.
Item {
    id: v
    property string json: "{}"
    property string wall
    property string who: "You"
    property string face
    property int chosen: -1
    property bool waiting: false             // before anybody has touched it
    clip: true
    function tell(i) { if (typeof hand !== "undefined") hand.picked(i) }
    Item {
        width: 1920; height: 1920 * v.height / Math.max(1, v.width)
        scale: v.width / 1920; transformOrigin: Item.TopLeft
        Image { id: pic; anchors.fill: parent; source: v.wall; fillMode: Image.PreserveAspectCrop; sourceSize.width: 1920 }
        Door { id: door; name: v.who; face: v.face; says: "Locked"; moves: false; login: "you"; kind: s.typing.pad === "numbers" ? "numbers" : "letters"; buttons: [["sleep", "Sleep"], ["switch", "Switch user"], ["keyboard", "On-screen keyboard"]] }
        Timer { interval: 1000; repeat: true; running: true; onTriggered: s.now = new Date() }
        MouseArea { anchors.fill: parent; onClicked: v.tell(-1) }
        Scene {
            id: s
            anchors.fill: parent
            door: door; edit: true; under: pic; open: !v.waiting; chosen: v.chosen
            look: { try { return JSON.parse(v.json) } catch (e) { return ({}) } }
            facts: ({ battery: 80, network: "Home", mode: "locked", host: "sudosoc", up: "2 h 10 m" })
            onChosenChanged: if (chosen !== v.chosen) v.tell(chosen)
            onChanged: (at, x, y) => { if (typeof hand !== "undefined") hand.moved(at, x, y) }
        }
    }
}
