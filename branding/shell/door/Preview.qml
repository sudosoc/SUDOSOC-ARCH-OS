import QtQuick

// The lock screen as Settings shows it: the same scene, with nothing behind the
// door and everything free to be moved.
Item {
    id: v
    property string json: "{}"
    property string wall
    property int chosen: -1
    clip: true
    Item {
        width: 1920; height: 1920 * v.height / Math.max(1, v.width)
        scale: v.width / 1920; transformOrigin: Item.TopLeft
        Image { anchors.fill: parent; source: v.wall; fillMode: Image.PreserveAspectCrop; asynchronous: true }
        Door { id: door; name: "You"; says: "Locked"; moves: false; login: "you"; buttons: [["sleep", "Sleep"], ["switch", "Switch user"], ["keyboard", "On-screen keyboard"]] }
        Timer { interval: 1000; repeat: true; running: true; onTriggered: s.now = new Date() }
        MouseArea { anchors.fill: parent; onClicked: hand.picked(-1) }
        Scene {
            id: s
            anchors.fill: parent
            door: door; edit: true; chosen: v.chosen
            look: { try { return JSON.parse(v.json) } catch (e) { return ({}) } }
            facts: ({ battery: 80, network: "Home", mode: "locked", host: "sudosoc", up: "2 h 10 m" })
            onChosenChanged: if (chosen !== v.chosen) hand.picked(chosen)
            onChanged: (at, x, y) => hand.moved(at, x, y)
        }
    }
}
