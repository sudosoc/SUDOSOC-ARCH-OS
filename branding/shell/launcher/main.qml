import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.private.sessions as Sessions
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
import org.kde.plasma.extras as Extras
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin
import "settings.js" as Settings

// One menu for all three systems. Wine and Waydroid both register the
// programs they hold as ordinary .desktop files, so where a program came
// from is readable from its id, and that is what the rail on the left
// sorts by. What is pinned, what is hidden and how it is laid out are the
// widget's own configuration, changed from the menu itself: right-click a
// program, or the pencil at the bottom left.
PlasmoidItem {
    id: root
    Plasmoid.icon: "sudosoc"
    preferredRepresentation: compactRepresentation
    toolTipMainText: "SUDOSOC"
    toolTipSubText: "Applications, search and power"

    function origin(id) {
        const s = (id || "").toLowerCase();
        if (s.includes("waydroid")) return "android";
        if (s.includes("wine") || s.includes("bottles") || s.includes("proton")) return "windows";
        return "linux";
    }

    Kicker.RootModel {
        id: apps
        autoPopulate: false
        appletInterface: root
        appNameFormat: 0
        flat: true; sorted: true
        showSeparators: false
        showTopLevelItems: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false; showRecentDocs: false; showPowerSession: false
        showFavoritesPlaceholder: false
        Component.onCompleted: refresh()
    }
    Kicker.RunnerModel {
        id: runners
        appletInterface: root
        mergeResults: true
        runners: ["krunner_services", "krunner_systemsettings", "krunner_placesrunner", "krunner_recentdocuments",
                  "baloosearch", "calculator", "unitconverter", "krunner_shell", "locations"]
    }
    Sessions.SessionManagement { id: session }
    P5.DataSource {
        id: sh
        engine: "executable"
        onNewData: source => disconnectSource(source)
        // The number makes every call a new one; the same source twice is
        // otherwise answered from memory.
        function run(cmd) { connectSource(cmd + " # " + Date.now()); root.expanded = false }
    }
    readonly property var cfg: Plasmoid.configuration

    compactRepresentation: MouseArea {
        id: mark
        property bool wasOpen: false
        hoverEnabled: true
        Layout.minimumWidth: height * 1.7
        Accessible.name: "Applications"
        Accessible.role: Accessible.Button
        onPressed: wasOpen = root.expanded
        onClicked: root.expanded = !wasOpen
        Rectangle {
            anchors.fill: parent
            color: root.expanded || mark.containsMouse ? Skin.deep : "transparent"
            opacity: root.expanded ? 1 : .7
            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 2; color: Skin.line; visible: root.expanded }
        }
        Image {
            anchors.centerIn: parent; anchors.verticalCenterOffset: -1
            source: "../images/mark.svg"
            readonly property int side: Math.round(parent.height * .80)
            sourceSize: Qt.size(side, side); width: side; height: side
        }
    }

    fullRepresentation: Item {
        id: menu
        Layout.preferredWidth: 860; Layout.preferredHeight: 620
        Layout.minimumWidth: 720; Layout.minimumHeight: 480
        property string filter: root.cfg.start
        property bool editing: false
        property var counts: ({})
        property var programs: []          // every one: {row, name, icon, id, from}
        readonly property bool searching: search.text.length > 0
        readonly property var source: apps.count > 0 ? apps.modelForRow(0) : null
        readonly property var pinned: Array.from(root.cfg.pinned)
        readonly property var hidden: Array.from(root.cfg.hidden)
        readonly property var shown: {
            if (filter === "settings") return Settings.LIST;
            const seen = a => editing || !hidden.includes(a.id);
            if (filter === "pinned")
                return pinned.map(i => programs.find(a => a.id === i)).filter(a => a);
            return programs.filter(a => seen(a) && (filter === "all" || a.from === filter));
        }

        function launch(model, row) { model.trigger(row, "", null); root.expanded = false }
        function open(a) { if (a.go) sh.run("sudosoc-settings '" + a.go + "'"); else launch(source, a.row) }
        function toggle(key, id) {
            const l = Array.from(root.cfg[key]), at = l.indexOf(id);
            if (at < 0) l.push(id); else l.splice(at, 1);
            root.cfg[key] = l;
        }
        function move(id, by) {
            const l = pinned.slice(), at = l.indexOf(id), to = at + by;
            if (at < 0 || to < 0 || to >= l.length) return;
            l.splice(at, 1); l.splice(to, 0, id);
            root.cfg.pinned = l;
        }
        // The name of the .desktop file, and nothing a shell could trip on.
        function file(a) { return a.id.replace(/^applications:/, "").replace(/[^\w.@+-]/g, "") }

        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) { search.text = ""; menu.editing = false; menu.filter = root.cfg.start; grid.currentIndex = 0; search.forceActiveFocus() }
            }
        }

        // Reads each program once; everything shown is chosen from this.
        Instantiator {
            id: probe
            model: menu.source
            delegate: QtObject {
                required property int index
                required property string display
                required property var decoration
                required property string favoriteId
            }
            onObjectAdded: gather.restart()
            onObjectRemoved: gather.restart()
        }
        Timer {
            id: gather; interval: 60
            onTriggered: {
                const n = { all: 0, linux: 0, windows: 0, android: 0 }, l = [];
                for (let i = 0; i < probe.count; ++i) {
                    const o = probe.objectAt(i);
                    if (!o) continue;
                    const from = root.origin(o.favoriteId);
                    l.push({ row: o.index, name: o.display, icon: o.decoration, id: o.favoriteId, from: from });
                    if (!menu.hidden.includes(o.favoriteId)) { n.all++; n[from]++ }
                }
                menu.programs = l;
                menu.counts = n;
            }
        }
        onHiddenChanged: gather.restart()

        Extras.Menu {
            id: ctx
            property var a: ({})
            readonly property bool pin: menu.pinned.includes(a.id)
            function at(a, item, x, y) { ctx.a = a; visualParent = item; open(x, y) }
            Extras.MenuItem { text: "Open"; icon: "document-open"; onClicked: menu.open(ctx.a) }
            Extras.MenuItem { separator: true }
            Extras.MenuItem { text: ctx.pin ? "Unpin" : "Pin"; icon: ctx.pin ? "window-unpin" : "window-pin"; onClicked: menu.toggle("pinned", ctx.a.id) }
            Extras.MenuItem { text: "Move left"; icon: "go-previous"; visible: ctx.pin && menu.filter === "pinned"; onClicked: menu.move(ctx.a.id, -1) }
            Extras.MenuItem { text: "Move right"; icon: "go-next"; visible: ctx.pin && menu.filter === "pinned"; onClicked: menu.move(ctx.a.id, 1) }
            Extras.MenuItem { text: "Add to the dock"; icon: "preferences-desktop-taskbar"; onClicked: sh.run("sudosoc-dock add " + menu.file(ctx.a)) }
            Extras.MenuItem { text: "Put on the desktop"; icon: "user-desktop"; onClicked: sh.run("sudosoc-dock desktop " + menu.file(ctx.a)) }
            Extras.MenuItem { text: menu.hidden.includes(ctx.a.id) ? "Show in the menu" : "Hide from the menu"; icon: menu.hidden.includes(ctx.a.id) ? "view-visible" : "view-hidden"; onClicked: menu.toggle("hidden", ctx.a.id) }
            Extras.MenuItem { separator: true }
            Extras.MenuItem { text: "Rename or change icon"; icon: "document-edit"; onClicked: sh.run("kmenuedit") }
            Extras.MenuItem { text: "Details and removal"; icon: "sudosoc-arsenal"; onClicked: sh.run("sudosoc-arsenal desktop:" + menu.file(ctx.a)) }
        }

        component Filter: MouseArea {
            id: fl
            property string key
            property string label
            property string icon
            property int count: menu.counts[key] ?? 0
            readonly property bool off: Array.from(root.cfg.rail).includes(key)
            readonly property bool on: menu.filter === key && !menu.searching
            visible: menu.editing || !off
            opacity: off ? .45 : 1
            Layout.fillWidth: true; implicitHeight: 44
            hoverEnabled: true
            Accessible.role: Accessible.Button; Accessible.name: label
            onClicked: { search.text = ""; menu.filter = key; grid.currentIndex = 0; search.forceActiveFocus() }
            Rectangle { anchors.fill: parent; color: fl.on ? Skin.deep : Skin.surface2; opacity: fl.on ? 1 : fl.containsMouse ? .9 : 0 }
            Rectangle { width: 3; height: parent.height; color: Skin.line; visible: fl.on }
            Kirigami.Icon { x: 14; width: 26; height: 26; anchors.verticalCenter: parent.verticalCenter; source: fl.icon }
            Text { anchors { left: parent.left; leftMargin: 50; verticalCenter: parent.verticalCenter } text: fl.label; color: fl.on ? "#FFFFFF" : Skin.text; font.family: Skin.head; font.pixelSize: 16; font.weight: fl.on ? Font.DemiBold : Font.Medium }
            Text { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } visible: !menu.editing; text: fl.count; color: Skin.muted; font.family: Skin.head; font.pixelSize: 14 }
            Tick { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } visible: menu.editing && fl.key !== "all"; on: !fl.off; onClicked: menu.toggle("rail", fl.key) }
        }
        component Mini: MouseArea {
            id: mi
            property string name
            property bool on: true
            width: 24; height: 24; hoverEnabled: true
            Rectangle { anchors.fill: parent; color: mi.containsMouse ? Skin.accent : Skin.bg; opacity: .92; border.color: Skin.border }
            Glyph { anchors.centerIn: parent; width: 15; height: 15; name: mi.name; weight: 2; color: mi.containsMouse ? "#FFFFFF" : mi.on ? Skin.text : Skin.muted; opacity: mi.on ? 1 : .45 }
        }
        // Wide to grab, thin to look at.
        component Bar: C.ScrollBar {
            id: bar
            width: 14; padding: 0; minimumSize: .12
            policy: size < 1 ? C.ScrollBar.AlwaysOn : C.ScrollBar.AlwaysOff
            background: Rectangle { color: Skin.surface2; opacity: .5; width: 14 }
            contentItem: Item {
                implicitWidth: 14
                Rectangle { anchors { fill: parent; leftMargin: bar.hovered || bar.pressed ? 2 : 4; rightMargin: anchors.leftMargin } color: bar.pressed ? Skin.line : bar.hovered ? Skin.text : Skin.muted }
            }
        }
        // A small square switch, for while the menu is being changed.
        component Tick: MouseArea {
            id: tk
            property bool on
            width: 22; height: 22; hoverEnabled: true
            Plate { anchors.fill: parent; cut: 5; slash: false; fill: tk.on ? Skin.accent : Skin.bg; line: tk.containsMouse || tk.on ? Skin.line : Skin.muted }
            Glyph { anchors.centerIn: parent; width: 14; height: 14; name: "tick"; weight: 3; color: "#FFFFFF"; visible: tk.on }
        }

        RowLayout {
            anchors.fill: parent; spacing: 0
            // rail
            Item {
                Layout.preferredWidth: 206; Layout.fillHeight: true
                ColumnLayout {
                    anchors { fill: parent; rightMargin: 14 }
                    spacing: 2
                    Image { Layout.leftMargin: 14; Layout.topMargin: 14; Layout.bottomMargin: 22; source: "../images/wordmark.svg"; sourceSize.width: 150 }
                    Filter { icon: "sudosoc-welcome"; key: "pinned"; label: "Pinned"; count: menu.pinned.length }
                    Filter { icon: "applications-all"; key: "all"; label: "Everything" }
                    Filter { icon: "utilities-terminal"; key: "linux"; label: "Linux" }
                    Filter { icon: "wine-windows-app"; key: "windows"; label: "Windows" }
                    Filter { icon: "waydroid"; key: "android"; label: "Android" }
                    Rectangle { Layout.fillWidth: true; Layout.leftMargin: 14; Layout.topMargin: 6; Layout.bottomMargin: 6; implicitHeight: 1; color: Skin.border; opacity: .7 }
                    Filter { icon: "sudosoc-settings"; key: "settings"; label: "Settings"; count: Settings.LIST.length }
                    Item { Layout.fillHeight: true }
                    KCoreAddons.KUser { id: me }
                    MouseArea {
                        id: who
                        Layout.fillWidth: true; implicitHeight: 48; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        Accessible.role: Accessible.Button; Accessible.name: "Change your picture"
                        onClicked: { sh.run("sudosoc-settings Picture") }
                        Rectangle { anchors.fill: parent; color: Skin.surface2; opacity: who.containsMouse ? .9 : 0 }
                        // Read again each time the menu opens: a new picture has the old one's name.
                        Kirigami.ShadowedImage {
                            id: face
                            x: 12; width: 34; height: 34; radius: 17; anchors.verticalCenter: parent.verticalCenter
                            source: root.expanded ? me.faceIconUrl : ""; asynchronous: true; sourceSize: Qt.size(68, 68); fillMode: Image.PreserveAspectCrop
                            color: Skin.deep; border { width: 1; color: who.containsMouse ? Skin.line : Skin.border }
                        }
                        Text { anchors.centerIn: face; visible: face.status !== Image.Ready; text: (me.fullName || me.loginName).charAt(0).toUpperCase(); color: Skin.text; font.family: Skin.head; font.pixelSize: 16; font.weight: Font.DemiBold }
                        Text { anchors { left: face.right; leftMargin: 10; right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } text: me.fullName || me.loginName; elide: Text.ElideRight; color: Skin.text; font.family: Skin.head; font.pixelSize: 15; font.weight: Font.Medium }
                    }
                    MouseArea {
                        id: pencil
                        Layout.fillWidth: true; Layout.topMargin: 4; implicitHeight: 34; hoverEnabled: true
                        Accessible.role: Accessible.Button; Accessible.name: words.text
                        onClicked: menu.editing = !menu.editing
                        Rectangle { anchors.fill: parent; color: menu.editing ? Skin.accent : Skin.surface2; opacity: menu.editing ? 1 : pencil.containsMouse ? .9 : 0 }
                        Glyph { x: 14; width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter; name: menu.editing ? "tick" : "edit"; color: menu.editing ? "#FFFFFF" : Skin.muted }
                        Text { id: words; anchors { left: parent.left; leftMargin: 44; verticalCenter: parent.verticalCenter } text: menu.editing ? "Done" : "Change this menu"; color: menu.editing ? "#FFFFFF" : Skin.muted; font.family: Skin.head; font.pixelSize: 14; font.weight: Font.Medium }
                    }
                    Row {
                        Layout.leftMargin: 8; Layout.topMargin: 8; Layout.bottomMargin: 8; spacing: -2
                        SlantButton { width: 48; height: 34; glyph: "lock"; label: "Lock"; onClicked: { root.expanded = false; session.lock() } }
                        SlantButton { width: 48; height: 34; glyph: "sleep"; label: "Sleep"; visible: session.canSuspend; onClicked: { root.expanded = false; session.suspend() } }
                        SlantButton { width: 48; height: 34; glyph: "restart"; label: "Restart"; onClicked: { root.expanded = false; session.requestReboot() } }
                        SlantButton { width: 48; height: 34; glyph: "power"; label: "Shut down"; onClicked: { root.expanded = false; session.requestShutdown() } }
                    }
                }
                Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Skin.border; opacity: .6 }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.leftMargin: 14
                spacing: 12
                C.TextField {
                    id: search
                    Layout.fillWidth: true; Layout.topMargin: 6; Layout.rightMargin: 6; Layout.preferredHeight: 46
                    leftPadding: 18; rightPadding: 14
                    placeholderText: "Search apps, files and settings"; placeholderTextColor: Skin.muted
                    color: Skin.text; font.family: Skin.body; font.pixelSize: 16; selectionColor: Skin.deep
                    background: Plate { cut: 10; fill: Skin.bg; line: search.activeFocus ? Skin.line : Skin.border }
                    onTextChanged: { runners.query = text; results.currentIndex = 0 }
                    Keys.onPressed: e => {
                        const v = menu.searching ? results : grid;
                        if (e.key === Qt.Key_Down) { menu.searching ? v.incrementCurrentIndex() : v.moveCurrentIndexDown() }
                        else if (e.key === Qt.Key_Up) { menu.searching ? v.decrementCurrentIndex() : v.moveCurrentIndexUp() }
                        else if (e.key === Qt.Key_Right && !menu.searching) v.moveCurrentIndexRight();
                        else if (e.key === Qt.Key_Left && !menu.searching) v.moveCurrentIndexLeft();
                        else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { if (v.currentItem) v.currentItem.open() }
                        else if (e.key === Qt.Key_Escape) { if (menu.searching) search.text = ""; else root.expanded = false }
                        else return;
                        e.accepted = true;
                    }
                }
                Item {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; spacing: 8
                        visible: !menu.searching
                        // the tools, while the menu is being changed
                        Item {
                            Layout.fillWidth: true; Layout.rightMargin: 6; Layout.preferredHeight: 56
                            visible: menu.editing
                            Plate { anchors.fill: parent; cut: 10; fill: Skin.surface; line: Skin.border }
                            RowLayout {
                                anchors { fill: parent; leftMargin: 18; rightMargin: 14 }
                                spacing: 10
                                Text { text: "Icon size"; color: Skin.muted; font.family: Skin.body; font.pixelSize: 13 }
                                C.Slider {
                                    id: big
                                    Layout.preferredWidth: 130; from: 32; to: 80; stepSize: 8; snapMode: C.Slider.SnapAlways
                                    value: root.cfg.icon; onMoved: root.cfg.icon = value
                                    background: Rectangle { x: big.leftPadding; y: big.height / 2 - 1; width: big.availableWidth; height: 3; color: Skin.border; Rectangle { width: big.visualPosition * parent.width; height: 3; color: Skin.line } }
                                    handle: Rectangle { x: big.leftPadding + big.visualPosition * (big.availableWidth - width); y: big.height / 2 - 9; width: 9; height: 18; color: Skin.text }
                                }
                                Item { Layout.fillWidth: true }
                                Text { text: "Opens on"; color: Skin.muted; font.family: Skin.body; font.pixelSize: 13 }
                                Repeater {
                                    model: [["pinned", "Pinned"], ["all", "Everything"]]
                                    MouseArea {
                                        required property var modelData
                                        readonly property bool on: root.cfg.start === modelData[0]
                                        implicitWidth: t.width + 24; implicitHeight: 30
                                        onClicked: root.cfg.start = modelData[0]
                                        Rectangle { anchors.fill: parent; color: parent.on ? Skin.deep : "transparent"; border.color: parent.on ? Skin.line : Skin.border }
                                        Text { id: t; anchors.centerIn: parent; text: parent.modelData[1]; color: parent.on ? "#FFFFFF" : Skin.text; font.family: Skin.body; font.pixelSize: 13 }
                                    }
                                }
                            }
                        }
                        GridView {
                            id: grid
                            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                            model: menu.shown
                            readonly property int side: root.cfg.icon
                            readonly property real room: width - 18
                            cellWidth: Math.floor(room / Math.max(1, Math.floor(room / (side + 74)))); cellHeight: side + 68
                            boundsBehavior: Flickable.StopAtBounds
                            // Shrinking to a new list must not lose the place.
                            onModelChanged: if (currentIndex >= count) currentIndex = 0
                            C.ScrollBar.vertical: Bar {}
                            delegate: MouseArea {
                                id: cell
                                required property int index
                                required property var modelData
                                readonly property bool gone: menu.hidden.includes(modelData.id)
                                width: grid.cellWidth; height: grid.cellHeight
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton | Qt.RightButton
                                onEntered: grid.currentIndex = index
                                Accessible.role: Accessible.Button; Accessible.name: modelData.name
                                function open() { menu.open(modelData) }
                                onClicked: e => {
                                    if (e.button === Qt.RightButton) { if (!modelData.go) ctx.at(modelData, cell, e.x, e.y) }
                                    else if (!menu.editing || modelData.go) open();
                                }
                                Plate { anchors.fill: parent; anchors.margins: 4; cut: 10; visible: cell.GridView.isCurrentItem; fill: Skin.deep; line: "transparent" }
                                Kirigami.Icon { anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 14 } width: grid.side; height: grid.side; source: cell.modelData.icon; opacity: cell.gone ? .35 : 1 }
                                Text {
                                    anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: grid.side + 21; margins: 9 }
                                    text: cell.modelData.name; color: cell.gone ? Skin.muted : Skin.text; font.family: Skin.body; font.pixelSize: 13; textFormat: Text.PlainText
                                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: .95
                                }
                                // one in each corner, clear of the picture
                                Item {
                                    anchors { fill: parent; margins: 6 }
                                    visible: menu.editing && !cell.modelData.go
                                    Mini { name: "pin"; on: menu.pinned.includes(cell.modelData.id); onClicked: menu.toggle("pinned", cell.modelData.id) }
                                    Mini { anchors.right: parent.right; name: "eye"; on: !cell.gone; visible: menu.filter !== "pinned"; onClicked: menu.toggle("hidden", cell.modelData.id) }
                                    Mini { y: 32; name: "left"; visible: menu.filter === "pinned" && cell.index > 0; onClicked: menu.move(cell.modelData.id, -1) }
                                    Mini { anchors.right: parent.right; y: 32; name: "right"; visible: menu.filter === "pinned" && cell.index < grid.count - 1; onClicked: menu.move(cell.modelData.id, 1) }
                                }
                            }
                        }
                    }
                    ListView {
                        id: results
                        anchors.fill: parent; clip: true; spacing: 2
                        visible: menu.searching
                        model: menu.searching && runners.count > 0 ? runners.modelForRow(0) : null
                        boundsBehavior: Flickable.StopAtBounds
                        C.ScrollBar.vertical: Bar {}
                        delegate: MouseArea {
                            id: hit
                            required property int index
                            required property var model
                            width: results.width - 18; height: 50; hoverEnabled: true
                            onEntered: results.currentIndex = index
                            function open() { menu.launch(results.model, index) }
                            onClicked: open()
                            Rectangle { anchors.fill: parent; color: Skin.deep; visible: hit.ListView.isCurrentItem; Rectangle { width: 3; height: parent.height; color: Skin.line } }
                            Kirigami.Icon { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 30; source: hit.model.decoration }
                            Column {
                                anchors { left: parent.left; leftMargin: 60; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                                Text { width: parent.width; text: hit.model.display; textFormat: Text.PlainText; elide: Text.ElideRight; color: Skin.text; font.family: Skin.body; font.pixelSize: 15 }
                                Text { width: parent.width; visible: text.length > 0; text: hit.model.description || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Skin.muted; font.family: Skin.body; font.pixelSize: 12 }
                            }
                        }
                    }
                    Text {
                        anchors.centerIn: parent; width: parent.width * .8; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                        visible: menu.searching ? (!results.model || results.count === 0) : grid.count === 0
                        text: menu.searching ? "Nothing matches \u201C" + search.text + "\u201D."
                            : menu.filter === "windows" ? "No Windows programs yet.\nDouble-click any .exe to install one."
                            : menu.filter === "android" ? "No Android apps yet.\nRun sudosoc-android start to set Android up."
                            : menu.filter === "pinned" ? "Nothing pinned yet.\nRight-click a program and choose Pin."
                            : "No applications."
                        color: Skin.muted; font.family: Skin.body; font.pixelSize: 15
                    }
                }
            }
        }
    }
}
