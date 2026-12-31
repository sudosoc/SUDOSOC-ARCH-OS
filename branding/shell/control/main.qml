import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin

// The control centre: network, sound, light, power and protection behind one
// button on the bar. Everything is done by sudosoc-control, which is also a
// command; which tiles there are and in what order is this widget's own.
PlasmoidItem {
    id: root
    Plasmoid.icon: "sudosoc-glyph-sliders"
    preferredRepresentation: compactRepresentation
    toolTipMainText: "Control centre"
    toolTipSubText: [s.wired || s.wifi.name || "Not connected", snd.item && snd.item.there ? "Sound " + (snd.item.muted ? "off" : snd.item.level + " %") : "", s.battery ? "Battery " + s.battery.level + " %" : ""].filter(x => x).join("\n")
    readonly property var cfg: Plasmoid.configuration
    readonly property var none: ({ have: false, on: false })
    property var s: ({ wifi: { have: false, on: false, name: "" }, wired: "", blue: none, sound: { have: false, level: 0 }, mic: { have: false }, bright: { have: false, level: 0 }, night: none, dark: { have: false, on: true }, power: { have: false, all: [] }, plane: none, vpn: [], battery: null })
    property string mode: ""
    property string busy: ""                 // the tile that is changing
    property string note: ""
    property string page: ""                 // wifi bluetooth output vpn power, or the tiles
    property var list: []
    property bool asked: false
    property bool editing: false
    readonly property bool lab: mode === "lab"
    onExpandedChanged: () => { if (root.expanded) { page = ""; editing = false; note = ""; look() } }

    P5.DataSource {
        id: sh
        engine: "executable"
        onNewData: (src, d) => {
            disconnectSource(src);
            const what = src.split(" # ")[0];
            if (what === "sudosoc-control --json") { try { root.s = JSON.parse(d.stdout) } catch (e) { } return }
            if (what === "sudosoc-mode --porcelain") { root.mode = (d.stdout.match(/^mode=(\w+)/m) || ["", ""])[1]; return }
            if (what.endsWith(" list") || what === "sudosoc-control outputs") { try { root.list = JSON.parse(d.stdout) } catch (e) { root.list = [] } root.asked = false; return }
            root.busy = "";
            if (d["exit code"]) root.note = d.stderr.trim().split("\n")[0].slice(0, 160);
            root.look();
            if (root.page) root.open(root.page);
        }
        function run(cmd) { connectSource(cmd + " # " + Date.now()) }
    }
    Timer { interval: 3000; repeat: true; running: root.expanded && root.busy === "" && !hold.held; onTriggered: root.look() }
    Timer { interval: 60000; repeat: true; running: true; triggeredOnStart: true; onTriggered: root.look() }
    QtObject { id: hold; property bool held: false }
    function look() { sh.run("sudosoc-control --json"); sh.run("sudosoc-mode --porcelain") }
    function quote(t) { return "'" + String(t).replace(/'/g, "'\\''") + "'" }
    function set(tile, cmd) { busy = tile; note = ""; sh.run("sudosoc-control " + cmd) }
    function go(cmd) { sh.run(cmd); root.expanded = false }
    function open(p) {
        if (p !== page) list = [];
        page = p;
        if (p === "wifi" || p === "bluetooth") { asked = true; sh.run("sudosoc-control " + p + " list") }
        else if (p === "output") { asked = true; sh.run("sudosoc-control outputs") }
        else if (p === "vpn") list = s.vpn;
        else if (p === "power") list = s.power.all.map(x => ({ id: x, name: ({ saver: "Power saver", balanced: "Balanced", performance: "Performance" })[x], on: x === s.power.now }));
    }
    function pick(i) {
        if (page === "wifi") set("wifi", "wifi join " + quote(i.id));
        else if (page === "bluetooth") set("bluetooth", "bluetooth " + (i.on ? "disconnect " : "connect ") + quote(i.id));
        else if (page === "output") set("output", "output " + i.id);
        else if (page === "vpn") set("vpn", "vpn " + quote(i.id) + (i.on ? " off" : " on"));
        else if (page === "power") set("power", "power " + i.id);
    }

    Loader { id: net; source: "LiveNet.qml" }
    Loader { id: snd; source: "LiveSound.qml" }
    // A connection that goes and does not come back within half a minute is worth
    // a word, once, with a way to find out why. One you switched off is not.
    readonly property bool away: !!(net.item && /limited|disconnect|unavail|none/.test(net.item.picture)) && s.plane.on === false && (s.wifi.on || !s.wifi.have)
    property bool had: false
    onAwayChanged: if (!away) had = true
    Timer { interval: 30000; running: root.away && root.had; onTriggered: { root.had = false; sh.run("sudosoc-fix network --offer") } }

    readonly property var tiles: ({
        wifi: { name: "Wi-Fi", glyph: s.wifi.on ? "wifi" : "wifi-off", have: s.wifi.have, on: s.wifi.on, says: !s.wifi.on ? "Off" : s.wifi.name || "Not connected", more: "wifi", act: () => set("wifi", "wifi " + (s.wifi.on ? "off" : "on")) },
        wired: { name: "Cable", glyph: "nodes", have: s.wired !== "" && !s.wifi.have, on: true, says: s.wired, act: () => go("sudosoc-settings Connections") },
        bluetooth: { name: "Bluetooth", glyph: "bluetooth", have: s.blue.have, on: s.blue.on, says: !s.blue.on ? "Off" : (s.blue.names || []).join(", ") || "On", more: "bluetooth", act: () => set("bluetooth", "bluetooth " + (s.blue.on ? "off" : "on")) },
        mode: { name: lab ? "Lab" : "Locked", glyph: lab ? "flask" : "lock", have: mode !== "", on: true, tone: lab ? Skin.warning : Skin.success, says: lab ? "Private networks get in" : "Nothing gets in", act: () => { busy = "mode"; sh.run("SUDO_ASKPASS=/usr/lib/sudosoc/sudosoc-askpass sudo -A sudosoc-mode " + (lab ? "locked" : "lab")) } },
        vpn: { name: "VPN", glyph: "key", have: s.vpn.length > 0, on: s.vpn.some(v => v.on), says: (s.vpn.find(v => v.on) || { name: "Off" }).name, more: "vpn", act: () => { const v = s.vpn.find(v => v.on) || s.vpn[0]; set("vpn", "vpn " + quote(v.id) + (v.on ? " off" : " on")) } },
        power: { name: "Power", glyph: "bolt", have: s.power.have, on: s.power.now === "performance", says: ({ saver: "Saver", balanced: "Balanced", performance: "Performance" })[s.power.now] || "", more: "power", act: () => { const l = s.power.all; set("power", "power " + l[(l.indexOf(s.power.now) + 1) % l.length]) } },
        night: { name: "Night light", glyph: "moon", have: s.night.have, on: s.night.on, says: s.night.on ? "Warm in the evening" : "Off", act: () => set("night", "night " + (s.night.on ? "off" : "on")) },
        dark: { name: "Dark", glyph: "contrast", have: s.dark.have, on: s.dark.on, says: s.dark.on ? "By night" : "By day", act: () => set("dark", s.dark.on ? "day" : "dark") },
        plane: { name: "Plane", glyph: "plane", have: s.plane.have, on: s.plane.on, says: s.plane.on ? "No radio" : "Off", act: () => set("plane", "plane " + (s.plane.on ? "off" : "on")) },
        mic: { name: "Microphone", glyph: s.mic.muted ? "mic-off" : "mic", have: s.mic.have, on: !s.mic.muted, says: s.mic.muted ? "Nobody hears you" : "On", act: () => set("mic", "mic " + (s.mic.muted ? "on" : "off")) },
        capture: { name: "Screenshot", glyph: "camera", have: true, on: false, says: "A part, or all of it", act: () => go("sleep .4; spectacle -r") },
        text: { name: "Copy text", glyph: "text", have: true, on: false, says: "From anywhere on screen", act: () => go("sleep .4; sudosoc-grab") },
        lock: { name: "Lock", glyph: "lock", have: true, on: false, says: "Leave it safe", act: () => go("loginctl lock-session") }
    })
    readonly property var order: Array.from(cfg.tiles)
    readonly property var shown: order.filter(k => tiles[k] && tiles[k].have)
    readonly property var rest: Object.keys(tiles).filter(k => !order.includes(k) && tiles[k].have)
    function shift(k, by) { const l = order.slice(), v = shown, i = v.indexOf(k), o = v[i + by]; if (!o) return; l[order.indexOf(k)] = o; l[order.indexOf(o)] = k; cfg.tiles = l }

    component Words: Text { color: Skin.text; font.family: Skin.head; font.pixelSize: 14; font.weight: Font.Medium; textFormat: Text.PlainText; elide: Text.ElideRight }
    component Small: Words { color: Skin.muted; font.family: Skin.body; font.pixelSize: 12; font.weight: Font.Normal }

    compactRepresentation: MouseArea {
        id: face
        hoverEnabled: true
        implicitWidth: line.width + 18
        Layout.minimumWidth: implicitWidth; Layout.maximumWidth: implicitWidth
        property bool was: false
        Accessible.role: Accessible.Button; Accessible.name: root.toolTipMainText
        onPressed: was = root.expanded
        onClicked: root.expanded = !was
        onWheel: w => { if (snd.item) snd.item.to(snd.item.level + (w.angleDelta.y > 0 ? 5 : -5)) }
        Rectangle { anchors.fill: parent; color: Skin.deep; opacity: root.expanded ? 1 : face.containsMouse ? .7 : 0 }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 2; color: Skin.line; visible: root.expanded }
        Row {
            id: line
            anchors.centerIn: parent; spacing: 9
            readonly property int side: Math.min(20, face.height * .56)
            Glyph {
                // Plasma's name for how it is comes at once; ours only once a minute.
                readonly property string how: net.item ? net.item.picture : ""
                width: line.side; height: width
                name: how ? (/disconnect|unavail|offline|none/.test(how) ? "wifi-off" : /wired/.test(how) ? "nodes" : "wifi") : root.s.wired ? "nodes" : root.s.wifi.on && root.s.wifi.name ? "wifi" : "wifi-off"
            }
            Glyph { visible: !!(snd.item && snd.item.there); width: line.side; height: width; name: snd.item && (snd.item.muted || snd.item.level === 0) ? "volume-off" : snd.item && snd.item.level < 45 ? "volume-low" : "volume" }
            Row {
                visible: !!root.s.battery; spacing: 4; height: line.side
                Glyph { width: line.side; height: width; name: root.s.battery && root.s.battery.charging ? "charging" : "battery"; color: root.s.battery && root.s.battery.level < 15 && !root.s.battery.charging ? Skin.error : Skin.text }
                Words { height: parent.height; verticalAlignment: Text.AlignVCenter; font.pixelSize: 12; text: root.s.battery ? root.s.battery.level : "" }
            }
        }
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 400; Layout.minimumWidth: 400; Layout.maximumWidth: 400
        Layout.preferredHeight: all.implicitHeight + 20; Layout.minimumHeight: Layout.preferredHeight; Layout.maximumHeight: Layout.preferredHeight

        component Round: MouseArea {
            id: rd
            property string glyph
            property string says
            property bool on: false
            width: 34; height: 34; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Button; Accessible.name: says
            Plate { anchors.fill: parent; cut: 7; slash: rd.containsMouse; fill: rd.on ? Skin.accent : rd.containsMouse ? Skin.deep : Skin.surface2; line: rd.containsMouse ? Skin.line : Skin.border }
            Glyph { anchors.centerIn: parent; width: 18; height: 18; name: rd.glyph; color: rd.on ? "#FFFFFF" : rd.containsMouse ? Skin.seltext : Skin.text }
            Hint { text: rd.says; visible: rd.says !== "" && rd.containsMouse }
        }
        component Level: RowLayout {
            id: lv
            property string glyph
            property string says
            property real value: 0
            property bool more: false
            signal moved(real v)
            signal tapped()
            signal wide()
            Layout.fillWidth: true; spacing: 10
            Round { glyph: lv.glyph; says: lv.says; onClicked: lv.tapped() }
            C.Slider {
                id: sl
                Layout.fillWidth: true; implicitHeight: 34; from: 0; to: 100; stepSize: 1
                Accessible.name: lv.says
                Binding { target: sl; property: "value"; value: lv.value; when: !sl.pressed }
                onMoved: { hold.held = true; beat.restart() }
                onPressedChanged: if (!pressed) { lv.moved(value); let_.restart() }
                Timer { id: beat; interval: 60; onTriggered: lv.moved(sl.value) }
                Timer { id: let_; interval: 1200; onTriggered: hold.held = false }
                background: Rectangle {
                    x: sl.leftPadding; y: sl.height / 2 - 4; width: sl.availableWidth; height: 8; color: Skin.surface2; border.color: Skin.border
                    Rectangle { width: sl.visualPosition * parent.width; height: 8; color: Skin.line }
                }
                handle: Rectangle { x: sl.leftPadding + sl.visualPosition * (sl.availableWidth - width); y: sl.height / 2 - 11; width: 9; height: 22; color: Skin.text; transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.3, 0, 3, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } }
            }
            Words { text: Math.round(sl.pressed ? sl.value : lv.value); Layout.preferredWidth: 26; horizontalAlignment: Text.AlignRight }
            Round { visible: lv.more; glyph: "right"; says: "Where it is heard"; onClicked: lv.wide() }
        }
        component Tile: MouseArea {
            id: t
            required property string modelData
            readonly property var a: root.tiles[modelData]
            readonly property bool on: a.on && !root.editing
            width: (all.width - 8) / 2; height: 62; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Button; Accessible.name: a.name + ", " + a.says; Accessible.checked: a.on
            onClicked: if (!root.editing && root.busy === "") a.act()
            opacity: root.busy === modelData ? .55 : 1
            Plate { anchors.fill: parent; cut: 11; slash: t.on || t.containsMouse; cutLine: t.on && t.a.tone ? t.a.tone : Skin.line; fill: t.containsMouse ? Skin.deep : t.on ? Qt.tint(Skin.surface2, Qt.alpha(t.a.tone || Skin.link, .16)) : Skin.surface2; line: t.containsMouse ? Skin.line : Skin.border }
            Rectangle { visible: t.on; width: 3; anchors { left: parent.left; top: parent.top; bottom: parent.bottom; topMargin: 12; bottomMargin: 1; leftMargin: 1 } color: t.a.tone || Skin.line }
            Glyph { id: g; x: 15; anchors.verticalCenter: parent.verticalCenter; width: 24; height: 24; name: t.a.glyph; color: t.containsMouse ? Skin.seltext : t.on ? Skin.text : Skin.muted }
            Column {
                anchors { left: g.right; leftMargin: 12; right: more.visible || ed.visible ? (ed.visible ? ed.left : more.left) : parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                Words { width: parent.width; text: t.a.name; color: t.containsMouse ? Skin.seltext : Skin.text }
                Small { width: parent.width; text: root.busy === t.modelData ? "Changing..." : t.a.says }
            }
            MouseArea {
                id: more
                visible: !!t.a.more && !root.editing
                anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 32; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                Accessible.role: Accessible.Button; Accessible.name: t.a.name + ", more"
                onClicked: root.open(t.a.more)
                Rectangle { x: 0; y: 12; width: 1; height: parent.height - 24; color: Skin.border }
                Glyph { anchors.centerIn: parent; width: 15; height: 15; name: "right"; color: more.containsMouse ? Skin.line : Skin.muted }
                Hint { text: "Choose one"; visible: more.containsMouse }
            }
            Row {
                id: ed
                visible: root.editing; spacing: 2
                anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                Round { width: 24; height: 24; glyph: "left"; says: "Earlier"; onClicked: root.shift(t.modelData, -1) }
                Round { width: 24; height: 24; glyph: "right"; says: "Later"; onClicked: root.shift(t.modelData, 1) }
                Round { width: 24; height: 24; glyph: "cancel"; says: "Take away"; onClicked: root.cfg.tiles = root.order.filter(k => k !== t.modelData) }
            }
        }

        ColumnLayout {
            id: all
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
            spacing: 12
            RowLayout {
                spacing: 8
                Round { visible: root.page !== "" || root.editing; glyph: "left"; says: "Back"; onClicked: { root.page = ""; root.editing = false } }
                Words { Layout.fillWidth: true; font.pixelSize: 18; font.weight: Font.DemiBold; text: root.editing ? "Your tiles" : ({ wifi: "Wi-Fi", bluetooth: "Bluetooth", output: "Sound comes out of", vpn: "VPN", power: "Power" })[root.page] || "Control centre" }
                Round { visible: !root.page && !root.editing; glyph: "edit"; says: "Choose the tiles"; onClicked: root.editing = true }
                Round { visible: !root.editing; glyph: "gear"; says: "Settings"; onClicked: root.go("sudosoc-settings " + root.quote({ wifi: "Connections", bluetooth: "Bluetooth", output: "Sound", vpn: "VPN", power: "Power" }[root.page] || "")) }
                Round { visible: !root.page && !root.editing; glyph: "power"; says: "Leave, restart, shut down"; onClicked: root.go("busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptAll") }
            }
            Small { visible: root.note !== ""; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Skin.warning; text: root.note }
            Flow {
                visible: root.page === ""; Layout.fillWidth: true; spacing: 8
                Repeater { model: root.shown; Tile {} }
            }
            Flow {
                visible: root.editing && root.rest.length > 0; Layout.fillWidth: true; spacing: 8
                Repeater {
                    model: root.editing ? root.rest : []
                    Round { required property string modelData; width: 44; height: 40; glyph: root.tiles[modelData].glyph; says: "Add " + root.tiles[modelData].name; onClicked: root.cfg.tiles = root.order.concat([modelData]) }
                }
            }
            Level {
                visible: root.page === "" && !root.editing && !!(snd.item && snd.item.there)
                glyph: snd.item && snd.item.muted ? "volume-off" : "volume"; says: snd.item && snd.item.muted ? "Sound on" : "Sound off"; more: true
                value: snd.item ? (snd.item.muted ? 0 : snd.item.level) : 0
                onMoved: v => snd.item.to(v)
                onTapped: snd.item.mute()
                onWide: root.open("output")
            }
            Level {
                visible: root.page === "" && !root.editing && root.s.bright.have
                glyph: "sun"; says: "Brightness"; value: root.s.bright.level
                onMoved: v => sh.run("sudosoc-control bright " + Math.max(1, Math.round(v)))
                onTapped: root.go("sudosoc-settings Display")
            }
            // one of several
            ListView {
                visible: root.page !== ""; Layout.fillWidth: true; Layout.preferredHeight: Math.min(380, Math.max(60, contentHeight)); clip: true
                model: root.page !== "" ? root.list : []; spacing: 4; boundsBehavior: Flickable.StopAtBounds
                Small { anchors.centerIn: parent; visible: parent.count === 0; text: root.asked ? "Looking..." : root.page === "bluetooth" ? "Nothing is paired yet. Settings pairs it." : "Nothing here." }
                delegate: MouseArea {
                    id: it
                    required property var modelData
                    width: ListView.view.width; height: 46; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    Accessible.role: Accessible.Button; Accessible.name: modelData.name
                    onClicked: root.pick(modelData)
                    Rectangle { anchors.fill: parent; color: it.containsMouse ? Skin.deep : Skin.surface2; opacity: it.containsMouse ? 1 : .6 }
                    Rectangle { width: 3; height: parent.height; color: Skin.line; visible: it.modelData.on }
                    Glyph { x: 14; width: 20; height: 20; anchors.verticalCenter: parent.verticalCenter; name: ({ wifi: "wifi", bluetooth: "bluetooth", output: "volume", vpn: "key", power: "bolt" })[root.page] || "circle"; opacity: it.modelData.signal !== undefined ? .35 + it.modelData.signal / 150 : 1; color: it.containsMouse ? Skin.seltext : Skin.text }
                    Words { anchors { left: parent.left; leftMargin: 46; right: tail.left; rightMargin: 8; verticalCenter: parent.verticalCenter } text: it.modelData.name; color: it.containsMouse ? Skin.seltext : Skin.text }
                    Row {
                        id: tail
                        anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } spacing: 8
                        Small { text: it.modelData.on ? "In use" : it.modelData.battery != null ? it.modelData.battery + " %" : it.modelData.known ? "Known" : "" }
                        Glyph { visible: !!it.modelData.locked; width: 14; height: 14; name: "lock"; color: Skin.muted }
                    }
                }
            }
        }
    }
}
