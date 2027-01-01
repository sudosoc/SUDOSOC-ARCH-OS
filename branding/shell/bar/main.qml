import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin

// The lamp on the bar: green and locked, or amber and open. It opens to the
// switch itself and to what goes with it. Which pieces stand beside the lamp is
// this widget's own configuration, set in Settings > Appearance > Bar.
PlasmoidItem {
    id: root
    Plasmoid.icon: "preferences-security"
    preferredRepresentation: compactRepresentation
    toolTipMainText: known ? (lab ? "Lab" : "Locked") : "Protection is not set up"
    toolTipSubText: !known ? "sudosoc upgrade hardening"
        : (lab ? "Private networks can reach this machine" + (stays > 0 ? ", for " + span(stays) + " more" : "") : "Nothing gets in")
          + (s.scope ? "\nScope: " + s.scope : "") + "\nMiddle-click to switch"

    property var s: ({ mode: "", until: 0, scope: "", address: "", updates: 0, release: "", memory: 1, used: 0, disk: 0, free: 0 })
    property var before: null
    property int cpu: 0
    property string going: ""
    property int now: Date.now() / 1000
    readonly property bool known: s.mode !== ""
    readonly property bool lab: s.mode === "lab"
    readonly property int stays: lab && s.until > now ? s.until - now : 0
    readonly property color tone: !known ? Skin.muted : lab ? Skin.warning : Skin.success
    readonly property var cfg: Plasmoid.configuration

    function span(n) { const m = Math.ceil(n / 60); return Math.floor(m / 60) + ":" + String(m % 60).padStart(2, "0") }
    function quote(t) { return "'" + String(t).replace(/'/g, "'\\''") + "'" }

    P5.DataSource {
        id: look
        engine: "executable"
        connectedSources: ["sudosoc-bar-state"]
        interval: root.expanded ? 2000 : 5000
        onNewData: (source, data) => {
            root.now = Date.now() / 1000;
            try {
                const n = JSON.parse(data.stdout);
                if (root.before && n.total > root.before.total)
                    root.cpu = Math.round(100 - 100 * (n.idle - root.before.idle) / (n.total - root.before.total));
                root.before = n;
                root.s = n;
            } catch (e) { }
        }
    }
    P5.DataSource {
        id: sh
        engine: "executable"
        onNewData: source => {
            disconnectSource(source);
            if (source.includes("sudosoc-mode")) root.going = "";
            // Look at once, not at the next turn.
            look.connectedSources = []; look.connectedSources = ["sudosoc-bar-state"];
        }
        // The number makes every call a new one.
        function run(cmd) { connectSource(cmd + " # " + Date.now()) }
        function open(cmd) { run(cmd); root.expanded = false }
    }
    function change(to, time) {
        if (!known || going) return;
        going = to;
        // To lock needs no password; to let others in does.
        sh.run(to === "locked" ? "SUDO_ASKPASS=/usr/lib/sudosoc/sudosoc-askpass sudo -A /usr/lib/sudosoc/easy locked # sudosoc-mode"
                               : "SUDOSOC_ASKS_FOR='Lab mode: private networks get in' SUDO_ASKPASS=/usr/lib/sudosoc/sudosoc-askpass sudo -A sudosoc-mode " + to + (time ? " --for " + time : ""));
    }

    component Words: Text { color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.small; font.weight: Font.Medium; textFormat: Text.PlainText; verticalAlignment: Text.AlignVCenter }
    component Small: Words { color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.small; font.weight: Font.Normal }

    compactRepresentation: MouseArea {
        id: lamp
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        implicitWidth: line.width + 22
        Layout.minimumWidth: implicitWidth; Layout.maximumWidth: implicitWidth
        property bool wasOpen: false
        Accessible.role: Accessible.Button; Accessible.name: root.toolTipMainText
        onPressed: wasOpen = root.expanded
        onClicked: e => { if (e.button === Qt.MiddleButton) root.change(root.lab ? "locked" : "lab", ""); else root.expanded = !wasOpen }
        Touch { open: root.expanded; near: lamp.containsMouse }
        Row {
            id: line
            anchors.centerIn: parent; spacing: 12
            height: parent.height
            Row {
                spacing: 7; height: parent.height
                // the lamp: a slash of light with its own halo
                Item {
                    width: 14; height: parent.height
                    Rectangle { anchors.centerIn: parent; width: 18; height: 22; radius: 9; color: root.tone; opacity: .18 }
                    Rectangle {
                        id: bulb
                        anchors.centerIn: parent; width: 6; height: 15; color: root.tone
                        transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.34, 0, 2.6, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
                        SequentialAnimation on opacity {
                            running: root.going !== ""; loops: Animation.Infinite
                            onRunningChanged: if (!running) bulb.opacity = 1
                            NumberAnimation { to: .2; duration: 350 }
                            NumberAnimation { to: 1; duration: Skin.slow }
                        }
                    }
                }
                Words { visible: root.cfg.word; height: parent.height; text: root.going ? "..." : !root.known ? "Not set up" : root.lab ? "Lab" + (root.stays > 0 ? "  " + root.span(root.stays) : "") : "Locked"; color: root.lab ? Skin.warning : Skin.text }
            }
            Row {
                visible: root.cfg.scope && root.s.scope !== ""; spacing: 5; height: parent.height
                Glyph { name: "shield"; width: 14; height: 14; color: Skin.line; anchors.verticalCenter: parent.verticalCenter }
                Words { height: parent.height; text: root.s.scope.split(",")[0]; font.pixelSize: Skin.small }
            }
            Words { visible: text !== "" && (root.cfg.address || root.cfg.vpn && root.s.vpn === true); height: parent.height; text: (root.s.vpn ? "VPN  " : "") + root.s.address; font.pixelSize: Skin.small; color: root.s.vpn ? Skin.success : Skin.muted }
            Words { visible: root.cfg.load; height: parent.height; text: root.cpu + "%   " + (root.s.used / 1024).toFixed(1) + " GB"; font.pixelSize: Skin.small; color: root.cpu > 85 ? Skin.warning : Skin.muted }
            Row {
                visible: root.cfg.updates && (root.s.updates > 0 || root.s.release !== ""); spacing: 4; height: parent.height
                Glyph { name: "download"; width: 14; height: 14; color: root.s.release ? Skin.line : Skin.muted; anchors.verticalCenter: parent.verticalCenter }
                Words { height: parent.height; text: root.s.updates > 0 ? root.s.updates : ""; font.pixelSize: Skin.small; color: Skin.muted }
            }
        }
    }

    fullRepresentation: Item {
        id: card
        Layout.preferredWidth: 380; Layout.minimumWidth: 360; Layout.maximumWidth: 420
        Layout.preferredHeight: all.implicitHeight + 20; Layout.minimumHeight: Layout.preferredHeight; Layout.maximumHeight: Layout.preferredHeight

        component Half: MouseArea {
            id: h
            property string to
            property string glyph
            property color tone
            readonly property bool on: root.s.mode === to && !root.going
            Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 62
            hoverEnabled: true; enabled: root.known && !root.going
            cursorShape: on ? Qt.ArrowCursor : Qt.PointingHandCursor
            Accessible.role: Accessible.RadioButton; Accessible.name: to; Accessible.checked: on
            onClicked: if (!on) root.change(to, "")
            Plate { anchors.fill: parent; size: "card"; fill: h.on ? h.tone : h.containsMouse ? Skin.near : Skin.surface2; line: h.on ? h.tone : Skin.border; opacity: root.going === h.to ? .55 : 1 }
            Row {
                anchors.centerIn: parent; spacing: 10
                Glyph { name: h.glyph; width: 22; height: 22; weight: 2; color: h.on ? Skin.bg : Skin.muted; anchors.verticalCenter: parent.verticalCenter }
                Text { text: h.to === "lab" ? "Lab" : "Locked"; color: h.on ? Skin.bg : Skin.text; font.family: Skin.head; font.pixelSize: Skin.strong; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
            }
        }
        component Chip: MouseArea {
            id: ch
            property string text
            property bool strong: false
            implicitWidth: w.implicitWidth + 24; implicitHeight: 30; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Button; Accessible.name: text
            Plate { anchors.fill: parent; size: "button"; fill: ch.containsMouse ? Skin.near : ch.strong ? Skin.accent : Skin.surface2; line: ch.containsMouse ? Skin.rim : Skin.border; opacity: ch.enabled ? 1 : .4 }
            Words { id: w; anchors.centerIn: parent; text: ch.text; color: ch.containsMouse ? Skin.text : ch.strong ? "#FFFFFF" : Skin.text }
        }
        component Meter: ColumnLayout {
            property string name
            property string says
            property real part
            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 5
            RowLayout { Small { text: parent.parent.name; Layout.fillWidth: true } Words { text: parent.parent.says; font.pixelSize: Skin.small } }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: Skin.near
                Rectangle { width: parent.width * Math.min(1, Math.max(0, parent.parent.part)); height: 6; radius: 3; color: parent.parent.part > .9 ? Skin.line : Skin.accent; Behavior on width { NumberAnimation { duration: Skin.calm } } }
            }
        }
        component Rule: Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Skin.border; opacity: .7 }

        TextEdit { id: hand; visible: false }

        ColumnLayout {
            id: all
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: Skin.pad - 8 }
            spacing: 14
            RowLayout {
                spacing: 8
                Half { to: "locked"; glyph: "lock"; tone: Skin.success }
                Half { to: "lab"; glyph: "flask"; tone: Skin.warning }
            }
            Small {
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Skin.text
                text: root.going ? "Switching. It asks for your password." : !root.known ? "The protection stage has not been installed: sudosoc upgrade hardening"
                    : root.lab ? "Private networks can reach this machine, so listeners and shells work." + (root.stays > 0 ? " It locks itself in " + root.span(root.stays) + "." : " Switch back when you finish.")
                    : "For every day. Nothing gets in, and only programs you start reach out."
            }
            RowLayout {
                visible: root.known; spacing: 8
                Small { text: "Lab for"; Layout.fillWidth: true }
                Repeater { model: [["1 hour", "1h"], ["2 hours", "2h"], ["4 hours", "4h"]]; Chip { required property var modelData; text: modelData[0]; enabled: !root.going; onClicked: root.change("lab", modelData[1]) } }
            }
            Rule {}
            RowLayout {
                spacing: 8
                Glyph { name: "shield"; width: 18; height: 18; color: root.s.scope ? Skin.line : Skin.muted }
                C.TextField {
                    id: scope
                    Layout.fillWidth: true; implicitHeight: 32; leftPadding: 10; rightPadding: 10
                    placeholderText: "Scope: 10.10.14.0/24 example.com"; placeholderTextColor: Skin.muted
                    color: Skin.text; font.family: Skin.body; font.pixelSize: Skin.small; selectionColor: Skin.sel
                    background: Plate { size: "button"; fill: Skin.bg; line: scope.activeFocus ? Skin.line : Skin.border }
                    function fresh() { if (!activeFocus) text = String(root.s.scope).replace(/,/g, "") }
                    function save() { sh.run(text.trim() ? "sudosoc-scope set " + text.trim().split(/[\s,]+/).map(root.quote).join(" ") : "sudosoc-scope off"); focus = false }
                    Component.onCompleted: fresh()
                    onAccepted: save()
                    Connections { target: root; function onSChanged() { scope.fresh() } }
                }
                Chip { text: "Set"; visible: scope.activeFocus; onClicked: scope.save() }
                Chip { text: "Off"; visible: !scope.activeFocus && root.s.scope !== ""; onClicked: sh.run("sudosoc-scope off") }
            }
            RowLayout {
                visible: root.s.address !== ""; spacing: 8
                Glyph { name: "switch"; width: 18; height: 18; color: root.s.vpn ? Skin.success : Skin.muted }
                Words { text: root.s.address }
                Small { text: root.s.vpn ? "VPN, " + root.s.via : root.s.via || ""; Layout.fillWidth: true }
                Chip { id: copy; text: "Copy"; onClicked: { hand.text = root.s.address; hand.selectAll(); hand.copy(); text = "Copied"; back.restart() } Timer { id: back; interval: 1500; onTriggered: copy.text = "Copy" } }
            }
            RowLayout {
                spacing: 8
                Glyph { name: "download"; width: 18; height: 18; color: root.s.release ? Skin.line : Skin.muted }
                Words { text: root.s.release ? "SUDOSOC " + root.s.release + (root.s.updates > 1 ? "  and " + (root.s.updates - 1) + " more" : "") : root.s.updates > 0 ? root.s.updates + (root.s.updates === 1 ? " update" : " updates") : root.s.updates < 0 ? "Not looked yet" : "Up to date"; Layout.fillWidth: true }
                Chip { text: "Update"; strong: root.s.updates > 0; onClicked: sh.open("sudosoc-terminal --hold -e sudosoc update") }
            }
            Rule {}
            RowLayout {
                spacing: 16
                Meter { name: "Processor"; says: root.cpu + "%"; part: root.cpu / 100 }
                Meter { name: "Memory"; says: (root.s.used / 1024).toFixed(1) + " GB"; part: root.s.used / Math.max(1, root.s.memory) }
                Meter { name: "Disk"; says: root.s.free + " GB free"; part: root.s.disk / 100 }
            }
            RowLayout {
                Layout.topMargin: 2; spacing: 6
                Repeater {
                    model: [["terminal", "Terminal", "sudosoc-terminal"], ["camera", "Take a screenshot", "spectacle -r"], ["restart", "Take a snapshot of the system", "sudosoc-settings Snapshots"],
                            ["chip", "System monitor", "sudosoc-monitor"], ["lock", "Lock the screen", "loginctl lock-session"], ["gear", "What the bar shows", "sudosoc-settings Bar"]]
                    Push {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 38
                        glyph: modelData[0]; label: modelData[1]
                        onClicked: sh.open(modelData[2])
                    }
                }
            }
        }
    }
}
