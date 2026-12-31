import QtQuick
import org.kde.plasma.plasma5support as P5

// What the pieces show, and the few things the lock screen has to do outside
// itself, all through sudosoc-lock. In a file of its own: without it the screen
// still locks and unlocks, and only shows less.
Item {
    id: f
    property var facts: ({})
    signal answered(string what, string out, int code)
    P5.DataSource {
        engine: "executable"
        connectedSources: ["sudosoc-lock facts"]
        interval: 5000
        onNewData: (s, d) => { try { f.facts = JSON.parse(d.stdout) } catch (e) { } }
    }
    P5.DataSource {
        id: one
        engine: "executable"
        onNewData: (s, d) => { disconnectSource(s); f.answered(s.split(" # ")[0].replace("sudosoc-lock ", ""), d.stdout, d["exit code"]) }
    }
    function run(what) { one.connectSource("sudosoc-lock " + what + " # " + Date.now()) }
}
