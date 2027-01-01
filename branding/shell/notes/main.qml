import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.notificationmanager as Nm
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin
import "one.js" as One

// The notification centre: what was said, by which program, with the month
// under it and a way to be left alone for a while. The service behind it is
// Plasma's own, so no program knows the difference, and those of Android and
// of the phone come the same way.
PlasmoidItem {
    id: root
    Plasmoid.icon: "sudosoc-glyph-bell"
    preferredRepresentation: compactRepresentation
    toolTipMainText: quiet ? "Do not disturb" : many ? many + (many === 1 ? " notification" : " notifications") : "No notifications"
    toolTipSubText: quiet ? "Until " + when(until) : "Middle-click: do not disturb"
    readonly property int many: each.count
    property int seen: 0
    readonly property int fresh: Math.max(0, many - seen)
    property date now: new Date()
    readonly property var until: set.notificationsInhibitedUntil
    readonly property bool timed: !!until && !isNaN(until.getTime()) && until > now
    readonly property bool quiet: timed || set.notificationsInhibitedByApplication || (set.screensMirrored && set.inhibitNotificationsWhenScreensMirrored)
    readonly property var loc: Qt.locale("en_US")
    function when(d) { return !d || isNaN(d) ? "" : d.getFullYear() > now.getFullYear() + 1 ? "you say otherwise" : loc.toString(d, d.toDateString() === now.toDateString() ? "hh:mm" : "ddd hh:mm") }
    function rest(min) {
        const d = new Date();
        if (min === 0) d.setTime(0); else if (min < 0) d.setFullYear(d.getFullYear() + 5); else if (min === 1) { d.setDate(d.getDate() + 1); d.setHours(7, 0, 0) } else d.setMinutes(d.getMinutes() + min);
        set.notificationsInhibitedUntil = d;
        if (min === 0) set.revokeApplicationInhibitions();
        set.save(); now = new Date();
    }
    onExpandedChanged: () => { if (root.expanded) { now = new Date(); cal.at = new Date(now.getFullYear(), now.getMonth(), 1) } else seen = many }
    onManyChanged: if (expanded || many < seen) seen = many
    QtObject { id: cal; property date at: new Date(root.now.getFullYear(), root.now.getMonth(), 1) }
    Timer { interval: 30000; repeat: true; running: true; onTriggered: root.now = new Date() }

    Nm.Settings {
        id: set
        // Nobody who looks at a shared screen should read what comes in.
        Component.onCompleted: if (inhibitNotificationsWhenScreenSharing !== undefined && !root.Plasmoid.configuration.asked) { inhibitNotificationsWhenScreenSharing = true; inhibitNotificationsWhenScreensMirrored = true; save(); root.Plasmoid.configuration.asked = true }
    }
    Nm.Notifications {
        id: notes
        showExpired: true; showDismissed: true; showJobs: true
        sortMode: Nm.Notifications.SortByDate
        groupMode: Nm.Notifications.GroupApplicationsFlat
        groupLimit: 3
        expandUnread: true
        urgencies: Nm.Notifications.CriticalUrgency | Nm.Notifications.NormalUrgency | Nm.Notifications.LowUrgency
    }
    // The same without the lines for the programs, to be counted.
    // By what stands there, because the count of the model is told one late.
    Instantiator { id: each; model: every; delegate: QtObject { } }
    Nm.Notifications { id: every; showExpired: true; showDismissed: true; showJobs: false; groupMode: Nm.Notifications.GroupDisabled; urgencies: notes.urgencies }
    // What has just been said, drawn once however many bars there are. A window
    // of its own: inside this widget it would wait for the widget to be opened.
    QtObject {
        id: pops
        property bool first: false
        property var win: null
        onFirstChanged: {
            if (win) { win.destroy(); win = null }
            if (!first) return;
            const c = Qt.createComponent("Popups.qml");
            win = c.createObject(null, { set: set, quiet: Qt.binding(() => root.quiet), read: Qt.binding(() => root.expanded) });
            if (!win) console.warn("The popups could not be drawn:", c.errorString());
        }
        // Plasma's part draws its popups for as long as the desktop runs, even when
        // it has just been taken out of the tray. So ours begin at the next start,
        // and nothing is ever said twice: this is read once, and not followed.
        Component.onCompleted: if (Plasmoid.configuration.popups) One.join(pops)
        Component.onDestruction: { One.leave(pops); if (win) win.destroy() }
    }
    P5.DataSource { id: sh; engine: "executable"; onNewData: s => disconnectSource(s); function run(c) { connectSource(c + " # " + Date.now()); root.expanded = false } }

    component Words: Text { color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.word; font.weight: Font.Medium; textFormat: Text.PlainText; elide: Text.ElideRight }
    component Small: Words { color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.small; font.weight: Font.Normal }
    component Round: MouseArea {
        id: rd
        property string glyph
        property string says
        property int side: 30
        width: side; height: side; implicitWidth: side; implicitHeight: side; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.Button; Accessible.name: says
        Rectangle { anchors.fill: parent; radius: Skin.rb; color: rd.containsMouse ? Skin.near : "transparent"; border.color: rd.containsMouse ? Skin.rim : "transparent" }
        Glyph { anchors.centerIn: parent; width: rd.side * .55; height: width; name: rd.glyph; color: rd.containsMouse ? Skin.text : Skin.muted }
        Hint { text: rd.says; visible: rd.says !== "" && rd.containsMouse }
    }
    component Chip: MouseArea {
        id: ch
        property string text
        property bool on: false
        implicitWidth: w.implicitWidth + 22; implicitHeight: 28; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.Button; Accessible.name: text
        Plate { anchors.fill: parent; size: "button"; fill: ch.containsMouse ? Skin.near : ch.on ? Skin.accent : Skin.surface2; line: ch.containsMouse ? Skin.rim : Skin.border }
        Words { id: w; anchors.centerIn: parent; text: ch.text; font.pixelSize: Skin.small; color: ch.on ? "#FFFFFF" : Skin.text }
    }

    compactRepresentation: MouseArea {
        id: face
        hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        Layout.minimumWidth: height * 1.05; Layout.maximumWidth: height * 1.05
        property bool was: false
        Accessible.role: Accessible.Button; Accessible.name: root.toolTipMainText
        onPressed: was = root.expanded
        onClicked: e => { if (e.button === Qt.MiddleButton) root.rest(root.quiet ? 0 : -1); else root.expanded = !was }
        Touch { open: root.expanded; near: face.containsMouse }
        Glyph { id: bell; anchors.centerIn: parent; width: Math.min(20, face.height * .56); height: width; name: root.quiet ? "bell-off" : "bell"; color: root.quiet ? Skin.muted : Skin.text }
        Rectangle {
            visible: root.fresh > 0 && !root.quiet
            anchors { left: bell.right; leftMargin: -8; bottom: bell.top; bottomMargin: -9 }
            width: Math.max(13, n.implicitWidth + 6); height: 13; radius: 6.5; color: Skin.accent
            Text { id: n; anchors.centerIn: parent; text: root.fresh > 99 ? "99" : root.fresh; color: "#FFFFFF"; font.family: Skin.head; font.pixelSize: Skin.tiny; font.weight: Font.Bold }
        }
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 420; Layout.minimumWidth: 420; Layout.maximumWidth: 420
        id: pane
        // As tall as the screen has room for: what waits is why it was opened,
        // and three of them are seen without scrolling.
        readonly property int room: Math.max(520, (Screen.height || 1080) - 150)
        readonly property bool months: Plasmoid.configuration.month
        Layout.preferredHeight: Math.min(room, 920); Layout.minimumHeight: Math.min(room, 640); Layout.maximumHeight: room

        ColumnLayout {
            anchors { fill: parent; margins: 10 }
            spacing: 10
            RowLayout {
                spacing: 4
                Words { Layout.fillWidth: true; text: "Notifications"; font.pixelSize: Skin.strong; font.weight: Font.DemiBold }
                Round { glyph: "gear"; says: "Which programs may, and how"; onClicked: sh.run("sudosoc-settings Notifications") }
                Round { visible: root.many > 0; glyph: "broom"; says: "Clear all"; onClicked: notes.clear(Nm.Notifications.ClearExpired) }
            }
            RowLayout {
                spacing: 6
                Glyph { name: root.quiet ? "bell-off" : "bell"; width: 18; height: 18; color: root.quiet ? Skin.text : Skin.muted }
                Small { Layout.fillWidth: true; color: Skin.text; font.pixelSize: Skin.small; text: root.quiet ? (root.timed ? "Quiet until " + root.when(root.until) : "Quiet while a program asks for it") : "Leave me alone for" }
                Chip { visible: !root.quiet; text: "1 h"; onClicked: root.rest(60) }
                Chip { visible: !root.quiet; text: "4 h"; onClicked: root.rest(240) }
                Chip { visible: !root.quiet; text: "Morning"; onClicked: root.rest(1) }
                Chip { visible: !root.quiet; text: "Always"; onClicked: root.rest(-1) }
                Chip { visible: root.quiet; text: "Let them in"; on: true; onClicked: root.rest(0) }
            }
            ListView {
                id: list
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: Math.min(300, contentHeight); clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds
                model: root.expanded ? notes : null
                C.ScrollBar.vertical: C.ScrollBar { id: bar; width: 6; policy: size < 1 ? C.ScrollBar.AlwaysOn : C.ScrollBar.AlwaysOff; contentItem: Rectangle { radius: 3; color: bar.pressed || bar.hovered ? Skin.text : Skin.border } background: null }
                Column {
                    anchors.centerIn: parent; visible: list.count === 0; spacing: 10
                    Glyph { anchors.horizontalCenter: parent.horizontalCenter; name: "tick"; width: 40; height: 40; weight: 1.3; color: Skin.muted }
                    Small { text: "Nothing waits for you."; font.pixelSize: Skin.word }
                }
                delegate: Item {
                    id: nt
                    required property var model
                    required property int index
                    readonly property bool head: model.isGroup === true
                    readonly property var at: notes.index(index, 0)
                    width: ListView.view.width - (bar.size < 1 ? 10 : 0); height: head ? 32 : body.implicitHeight + 22
                    // one line for the program
                    RowLayout {
                        visible: nt.head; anchors { fill: parent; topMargin: 4 } spacing: 8
                        Kirigami.Icon { source: nt.model.applicationIconName || String(nt.model.applicationName || "").toLowerCase() || "sudosoc-glyph-bell"; fallback: "sudosoc-glyph-bell"; implicitWidth: 18; implicitHeight: 18 }
                        Words { Layout.fillWidth: true; text: nt.model.applicationName || "The system"; font.pixelSize: Skin.small }
                        Small { visible: (nt.model.groupChildrenCount || 0) > (nt.model.expandedGroupChildrenCount || 0); text: nt.model.groupChildrenCount + " in all" }
                        Round { side: 24; glyph: nt.model.isGroupExpanded ? "up" : "down"; says: nt.model.isGroupExpanded ? "Fewer" : "All of them"; visible: nt.model.groupChildrenCount > 3; onClicked: nt.model.isGroupExpanded = !nt.model.isGroupExpanded }
                        Round { side: 24; glyph: "cancel"; says: "Clear these"; onClicked: notes.close(nt.at) }
                    }
                    // or what it said
                    MouseArea {
                        id: hit
                        visible: !nt.head; anchors.fill: parent; hoverEnabled: true
                        cursorShape: nt.model.hasDefaultAction ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: if (nt.model.hasDefaultAction) { notes.invokeDefaultAction(nt.at); root.expanded = false }
                        Rectangle { anchors.fill: parent; radius: Skin.rc; color: Skin.surface2; opacity: hit.containsMouse ? 1 : .6 }
                        Slash { x: 5; y: 11; height: 16; visible: nt.model.urgency === Nm.Notifications.CriticalUrgency }
                        ColumnLayout {
                            id: body
                            anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: 14; rightMargin: 10; topMargin: 10 }
                            spacing: 3
                            RowLayout {
                                spacing: 8
                                Kirigami.Icon { visible: !nt.model.isInGroup; source: nt.model.applicationIconName || (typeof nt.model.iconName === "string" && nt.model.iconName) || "sudosoc-glyph-bell"; implicitWidth: 18; implicitHeight: 18 }
                                Words { Layout.fillWidth: true; text: nt.model.summary || nt.model.applicationName || "" }
                                Small {
                                    readonly property string ago: { const d = nt.model.updated && !isNaN(nt.model.updated) ? nt.model.updated : nt.model.created, m = Math.floor((root.now - d) / 60000); return isNaN(m) ? "" : m < 1 ? "now" : m < 60 ? m + " min" : m < 1440 ? Math.floor(m / 60) + " h" : root.loc.toString(d, "d MMM") }
                                    text: nt.model.type === Nm.Notifications.JobType && nt.model.jobState !== Nm.Notifications.JobStateStopped ? (nt.model.percentage || 0) + " %" : ago
                                }
                                Round { side: 22; opacity: hit.containsMouse || containsMouse ? 1 : .4; glyph: "cancel"; says: "Clear"; onClicked: notes.close(nt.at) }
                            }
                            Small {
                                visible: text !== ""; Layout.fillWidth: true; wrapMode: Text.Wrap; maximumLineCount: 4; color: Skin.text; opacity: .85; font.pixelSize: Skin.small
                                // Their words, and nothing that a program could draw with them.
                                text: String(nt.model.body || "").replace(/<br\s*\/?>/gi, "\n").replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&").trim()
                            }
                            Flow {
                                visible: rep.count > 0; Layout.fillWidth: true; Layout.topMargin: 4; spacing: 6
                                Repeater { id: rep; model: nt.model.actionNames || []; Chip { required property string modelData; required property int index; text: (nt.model.actionLabels || [])[index] || modelData; onClicked: { notes.invokeAction(nt.at, modelData); root.expanded = false } } }
                            }
                        }
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Skin.border; opacity: .7 }
            // the month
            RowLayout {
                spacing: 4
                Words { Layout.fillWidth: true; text: root.loc.toString(cal.at, "MMMM yyyy"); font.pixelSize: Skin.word }
                Round { glyph: "circle"; says: "Today"; visible: cal.at.getMonth() !== root.now.getMonth() || cal.at.getFullYear() !== root.now.getFullYear(); onClicked: cal.at = new Date(root.now.getFullYear(), root.now.getMonth(), 1) }
                Round { glyph: "left"; says: "The month before"; onClicked: cal.at = new Date(cal.at.getFullYear(), cal.at.getMonth() - 1, 1) }
                Round { glyph: "right"; says: "The month after"; onClicked: cal.at = new Date(cal.at.getFullYear(), cal.at.getMonth() + 1, 1) }
                Round { glyph: pane.months ? "down" : "up"; says: pane.months ? "Fold the month" : "Show the month"; onClicked: Plasmoid.configuration.month = !pane.months }
            }
            GridLayout {
                id: month
                readonly property int first: Plasmoid.configuration.week % 7
                readonly property int skip: (cal.at.getDay() - first + 7) % 7
                visible: pane.months
                Layout.fillWidth: true; columns: 7; columnSpacing: 2; rowSpacing: 2
                Repeater { model: 7; Small { id: wd; required property int index; Layout.fillWidth: true; Layout.preferredWidth: 1; horizontalAlignment: Text.AlignHCenter; text: root.loc.dayName((index + month.first) % 7, Locale.NarrowFormat) ; HoverHandler { cursorShape: Qt.PointingHandCursor; id: over } TapHandler { onTapped: Plasmoid.configuration.week = (wd.index + month.first) % 7 } Hint { text: "Start the week here"; visible: over.hovered } } }
                Repeater {
                    model: 42
                    Item {
                        required property int index
                        readonly property date d: new Date(cal.at.getFullYear(), cal.at.getMonth(), index - month.skip + 1)
                        readonly property bool mine: d.getMonth() === cal.at.getMonth()
                        readonly property bool today: d.toDateString() === root.now.toDateString()
                        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 26
                        Plate { anchors.centerIn: parent; width: 34; height: 24; size: "button"; visible: parent.today; fill: Skin.accent; line: Skin.line }
                        Small { anchors.centerIn: parent; font.pixelSize: Skin.small; text: parent.d.getDate(); color: parent.today ? "#FFFFFF" : parent.mine ? Skin.text : Skin.muted; opacity: parent.mine || parent.today ? 1 : .45 }
                    }
                }
            }
        }
    }
}
