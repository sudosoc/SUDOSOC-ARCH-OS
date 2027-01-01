import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.kirigami as Kirigami
import "skin.js" as Skin
import "glyphs.js" as Glyphs
import "folders.js" as Folders

// What the dock stretches into. Folders first, then what is loose; a folder
// opens over the rest. Dragging a program onto a folder puts it in, onto
// another program makes a folder of the two, as on a phone.
Item {
    id: sheet
    property var host
    property var sh
    property size from: Qt.size(500, 70)       // the dock it grows out of
    property bool up: false
    signal gone()
    readonly property var cfg: host ? host.cfg : ({})
    readonly property var st: Folders.read(cfg.folders)
    readonly property var data_: host ? host.data_ : ({ tabs: [], tools: {}, kinds: {} })
    readonly property var hidden: Array.from(cfg.hidden || [])
    readonly property var programs: host ? host.programs.filter(a => !hidden.includes(a.id)) : []
    readonly property var sorted: Folders.sort(st, programs, data_.kinds || {})
    readonly property int pic: cfg.icon || 56
    readonly property int tw: pic + 58          // a tile
    readonly property int th: pic + 56
    property var inside: null                   // the folder or tab that is open
    property var trail: []
    property bool all: false
    property var held: null                     // what is being dragged
    property bool picking: false

    function open() { search.text = ""; inside = null; trail = []; picking = false; all = cfg.open === "all"; pop.shut(); up = true; search.forceActiveFocus() }
    function close() { up = false; pop.shut() }
    function clean(s) { return String(s).replace(/[^\w.@+-]/g, "") }
    function file(a) { return clean(a.id.replace(/^applications:/, "")) }
    function start(a) {
        if (a.tab) { go(a); return }
        if (a.tool) sh.run("sudosoc-menu run " + clean(a.tool));
        else {
            host.launch(a.row);
            let u = {}; try { u = JSON.parse(cfg.used || "{}") } catch (e) { }
            u[a.id] = (u[a.id] || 0) + 1;
            cfg.used = JSON.stringify(u);
        }
        close();
    }
    function go(f) { picking = false; if (inside) trail = trail.concat([inside]); inside = f }
    function out() { picking = false; if (trail.length) { inside = trail[trail.length - 1]; trail = trail.slice(0, -1) } else inside = null }
    function save(change) { const s = Folders.read(cfg.folders); change(s); cfg.folders = JSON.stringify(s) }
    // Read from what is there now: the folder that is open may just have changed.
    readonly property var now: !inside ? null : inside.tab ? inside : sorted.folders.find(f => f.id === inside.id) || null
    onNowChanged: if (inside && !now) { inside = null; trail = [] }
    readonly property var often: {
        let u = {}; try { u = JSON.parse(cfg.used || "{}") } catch (e) { }
        const l = programs.filter(a => u[a.id]).sort((a, b) => u[b.id] - u[a.id]);
        const first = ["org.kde.dolphin", "firefox", "sudosoc-terminal", "sudosoc-arsenal", "org.kde.kate", "sudosoc-settings", "sudosoc-monitor"].map(k => programs.find(a => a.id.includes(k + ".desktop"))).filter(a => a && !l.includes(a));
        return l.concat(first).slice(0, Math.max(4, Math.floor(home.width / tw)));
    }
    function tool(n, glyph) { const t = data_.tools[n], p = t[2] ? programs.find(a => a.id.endsWith(t[2])) : null; return { id: "pkg:" + n, tool: n, name: p ? p.name : n, about: t[0], have: t[1] === 1, icon: p ? p.icon : "", glyph: glyph } }
    function tab(t) { return { id: t.id, tab: true, name: t.name, glyph: t.icon, kids: (t.tabs || []).map(tab), tools: t.tools || [] } }
    readonly property var disciplines: cfg.tools ? (data_.tabs || []).map(tab) : []
    readonly property var hits: {
        const w = search.text.trim().toLowerCase();
        if (!w) return [];
        const l = programs.filter(a => a.name.toLowerCase().includes(w)).sort((a, b) => b.name.toLowerCase().startsWith(w) - a.name.toLowerCase().startsWith(w));
        const t = w.length < 2 ? [] : Object.keys(data_.tools || {}).filter(k => k.includes(w) || w.length > 3 && data_.tools[k][0].toLowerCase().includes(w)).map(k => tool(k, "terminal"));
        return l.concat(t.filter(a => a.have && !a.icon), t.filter(a => !a.have)).slice(0, 80);
    }

    // ------------------------------------------------------------- moving
    // The tile that is being dragged may not outlive the drop, so this is not its business.
    function letGo() { ghost.Drag.drop(); held = null }
    function move(a, to) { save(s => { s.moved[a.id] = to }) }
    function join(a, b) {                       // two programs, one new folder
        const id = "my-" + Date.now().toString(36);
        save(s => { s.own.push({ id: id, name: "New folder", glyph: "folder" }); s.moved[a.id] = id; if (b) s.moved[b.id] = id; if (s.order.length) s.order.push(id) });
        inside = { id: id }; trail = [];
        Qt.callLater(() => { word.forceActiveFocus(); word.selectAll() });
    }
    function rename(f, v) { save(s => { const o = s.own.find(x => x.id === f.id); if (o) o.name = v || "Folder"; else { const e = s.edit[f.id] = s.edit[f.id] || {}; if (v) e.name = v; else delete e.name } }) }
    function draw(f, v) { save(s => { const o = s.own.find(x => x.id === f.id); if (o) o.glyph = v; else (s.edit[f.id] = s.edit[f.id] || {}).glyph = v }) }
    function apart(f) {
        save(s => {
            if (f.own) { s.own = s.own.filter(x => x.id !== f.id); for (const k in s.moved) if (s.moved[k] === f.id) delete s.moved[k] }
            else for (const a of f.apps) s.moved[a.id] = "";
        });
        inside = null; trail = [];
    }
    function shift(f, by) {
        const l = sorted.folders.map(x => x.id), i = l.indexOf(f.id), to = i + by;
        if (to < 0 || to >= l.length) return;
        l.splice(i, 1); l.splice(to, 0, f.id);
        save(s => { s.order = l });
    }
    function about(a, item, x, y) {
        const p = item.mapToItem(sheet, x, y);
        if (a.apps) pop.at(p, [["Open", "folder", () => go(a)], ["Earlier", "left", () => shift(a, -1)], ["Later", "right", () => shift(a, 1)], [a.own ? "Take it apart" : "Let them all out", "cancel", () => apart(a)]]);
        else if (a.tool) pop.at(p, [[a.have ? "Open" : "Get it", a.have ? "play" : "download", () => start(a)], ["Its page in Arsenal", "target", () => { sh.run("sudosoc-arsenal pkg:" + clean(a.tool)); close() }]]);
        else if (!a.tab) pop.at(p, [["Open", "play", () => start(a)], ["New folder with it", "folder", () => join(a, null)], ["Out of its folder", "layers", () => move(a, "")], ["Add to the dock", "plus", () => sh.run("sudosoc-dock add " + file(a))],
            ["Name, icon and command", "edit", () => { sh.run("sudosoc-menu edit " + file(a)); close() }], ["Hide it here", "eye", () => { cfg.hidden = hidden.concat([a.id]) }], ["Details and removal", "trash", () => { sh.run("sudosoc-arsenal desktop:" + file(a)); close() }]]);
    }

    // -------------------------------------------------------------- pieces
    component Head: Text { color: Skin.muted; font.family: Skin.head; font.pixelSize: Skin.word; font.weight: Font.Medium }
    component Chip: MouseArea {
        id: ch
        property string text
        property string glyph
        property bool on: false
        implicitWidth: line.width + 22; implicitHeight: 34; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.Button; Accessible.name: text || glyph
        Rectangle { anchors.fill: parent; radius: Skin.rb; color: ch.on ? Skin.sel : ch.containsMouse ? Skin.surface2 : "transparent"; border.color: ch.on || ch.containsMouse ? Skin.rim : Skin.border }
        Row {
            id: line
            anchors.centerIn: parent; spacing: 7
            Glyph { visible: ch.glyph !== ""; name: ch.glyph; width: 16; height: 16; weight: 2; color: ch.on ? Skin.seltext : Skin.text; anchors.verticalCenter: parent.verticalCenter }
            Text { visible: ch.text !== ""; text: ch.text; color: ch.on ? Skin.seltext : Skin.text; font.family: Skin.body; font.pixelSize: Skin.word; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    component Tile: MouseArea {
        id: t
        property var a
        property bool here: false
        readonly property bool pack: !!(a.apps || a.tab)
        readonly property bool lacks: !!a.tool && !a.have
        width: sheet.tw; height: sheet.th
        hoverEnabled: true; preventStealing: sheet.held !== null
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        Accessible.role: Accessible.Button; Accessible.name: a.name
        property point down
        onPressed: e => down = Qt.point(e.x, e.y)
        onPositionChanged: e => {
            if (!pressed || pressedButtons !== Qt.LeftButton || a.tool || a.tab || a.apps) return;
            if (!sheet.held && Math.abs(e.x - down.x) + Math.abs(e.y - down.y) > 14) { pop.shut(); sheet.held = a }
            if (sheet.held) { const p = mapToItem(sheet, e.x, e.y); ghost.x = p.x - ghost.width / 2; ghost.y = p.y - ghost.height / 2 }
        }
        onReleased: if (sheet.held) sheet.letGo()
        onCanceled: sheet.held = null
        onClicked: e => { if (e.button === Qt.RightButton) sheet.about(a, t, e.x, e.y); else if (Math.abs(e.x - down.x) + Math.abs(e.y - down.y) <= 14) { if (t.pack) sheet.go(a); else sheet.start(a) } }
        DropArea {
            id: dropping
            anchors.fill: parent; enabled: sheet.held !== null && sheet.held !== t.a && !t.a.tab && !t.a.tool
            onDropped: { const a = sheet.held, b = t.a; if (b.apps) sheet.move(a, b.id); else if (sheet.now) sheet.move(a, sheet.now.id); else sheet.join(a, b) }
        }
        Plate { anchors { fill: parent; margins: 3 } size: "card"; lit: false; visible: t.containsMouse || t.here || dropping.containsDrag; fill: t.here ? Skin.sel : Skin.near; line: dropping.containsDrag ? Skin.line : "transparent"; opacity: .9 }
        Item {
            id: art
            anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 10 }
            width: sheet.pic; height: width; opacity: t.lacks ? .45 : 1
            scale: dropping.containsDrag ? 1.12 : 1
            Behavior on scale { NumberAnimation { duration: Skin.quick } }
            Kirigami.Icon { anchors.fill: parent; visible: !t.pack && !!t.a.icon; source: t.a.icon || "" }
            Glyph { anchors.centerIn: parent; visible: !t.pack && !t.a.icon; name: t.a.glyph || "terminal"; width: parent.width * .6; height: width }
            // a folder shows what is in it
            Plate {
                anchors.fill: parent; visible: t.pack; size: "card"; fill: Skin.surface2; line: Skin.border
                Grid {
                    readonly property int n: t.a.apps ? t.a.apps.length : 0
                    readonly property real s: sheet.pic * (n < 5 ? .33 : .235)
                    anchors.centerIn: parent; columns: n < 5 ? 2 : 3; spacing: sheet.pic * .05; visible: n > 0
                    // Drawn at 32 and made smaller: below that a theme answers with its line drawings.
                    Repeater { model: t.a.apps ? t.a.apps.slice(0, 9) : []; Item { required property var modelData; width: parent.s; height: width; Kirigami.Icon { anchors.centerIn: parent; width: 32; height: 32; scale: parent.width / 32; source: parent.modelData.icon } } }
                }
                Glyph { anchors.centerIn: parent; visible: !!t.a.tab || !!t.a.apps && !t.a.apps.length; name: t.a.glyph || ""; width: parent.width * .56; height: width; color: Skin.line; weight: 1.5 }
            }
        }
        Text {
            anchors { left: parent.left; right: parent.right; top: art.bottom; topMargin: 6; leftMargin: 5; rightMargin: 5 }
            text: t.a.name; textFormat: Text.PlainText; color: t.lacks ? Skin.muted : Skin.text; font.family: Skin.body; font.pixelSize: Skin.small
            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: .92
        }
        Glyph { visible: t.lacks; anchors { right: parent.right; top: parent.top; margins: 9 } width: 14; height: 14; name: "download"; color: Skin.muted }
    }
    component Bar: C.ScrollBar {
        id: bar
        width: 12; padding: 0; minimumSize: .1; policy: size < 1 ? C.ScrollBar.AlwaysOn : C.ScrollBar.AlwaysOff
        contentItem: Item { implicitWidth: 12; Rectangle { anchors { fill: parent; leftMargin: 3; rightMargin: 3 } radius: 3; color: bar.pressed ? Skin.line : bar.hovered ? Skin.text : Skin.muted } }
        background: null
    }

    // ------------------------------------------------------- it stretches
    property real side: 0                       // 0 is the dock, 1 is all of it
    property real rise: 0
    states: State { name: "up"; when: sheet.up; PropertyChanges { sheet.side: 1; sheet.rise: 1 } }
    readonly property bool still: cfg.motion === "none"
    transitions: [
        Transition {
            to: "up"
            ParallelAnimation {
                NumberAnimation { target: sheet; property: "side"; duration: sheet.still ? 0 : sheet.cfg.motion === "rise" ? 1 : Skin.slow; easing.type: Easing.OutBack; easing.overshoot: 1.1 }
                SequentialAnimation {
                    PauseAnimation { duration: sheet.still || sheet.cfg.motion === "rise" ? 0 : 90 }
                    NumberAnimation { target: sheet; property: "rise"; duration: sheet.still ? 0 : Skin.slow; easing.type: Easing.OutBack; easing.overshoot: .7 }
                }
            }
        },
        Transition {
            to: ""
            SequentialAnimation {
                ParallelAnimation {
                    NumberAnimation { target: sheet; property: "rise"; duration: sheet.still ? 0 : Skin.calm; easing.type: Easing.InCubic }
                    SequentialAnimation { PauseAnimation { duration: sheet.still ? 0 : 50 } NumberAnimation { target: sheet; property: "side"; duration: sheet.still ? 0 : Skin.calm; easing.type: Easing.InCubic } }
                }
                ScriptAction { script: { sheet.inside = null; sheet.trail = []; sheet.gone() } }
            }
        }
    ]
    Rectangle { anchors.fill: parent; radius: Skin.rb; color: sheet.cfg.behind === "deep" ? Skin.bg : "#000000"; opacity: ({ dim: .42, blur: .3, deep: .9, clear: 0 }[sheet.cfg.behind] ?? .42) * Math.min(1, sheet.rise) }
    // KWin blurs whole parts at once, so it is asked when the sheet has nearly
    // come, and let go as soon as it leaves.
    Loader { id: pane; active: sheet.cfg.behind === "blur" || (sheet.cfg.body || "glass") !== "solid"; source: "Pane.qml" }
    readonly property bool blurs: up && rise > .3
    onBlursChanged: glaze()
    function glaze() {
        const w = sheet.Window.window;
        if (!pane.item || !w) return;
        if (!blurs) pane.item.all(w, false);
        else if (sheet.cfg.behind === "blur") pane.item.all(w, true);
        else pane.item.part(w, true, (sheet.width - body.fullW) / 2, sheet.height - body.gap - body.fullH, body.fullW, body.fullH, Skin.rw);
    }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onClicked: sheet.close(); onWheel: e => e.accepted = true }

    Item {
        id: body
        readonly property real fullW: sheet.cfg.fill ? sheet.width - 24 : Math.min(sheet.width - 60, sheet.cfg.wide || 1120)
        readonly property real fullH: sheet.cfg.fill ? sheet.height - 52 : Math.min(sheet.height - 70, sheet.cfg.tall || 680)
        readonly property int gap: Skin.edge
        width: sheet.from.width + (fullW - sheet.from.width) * sheet.side
        height: Math.max(40, sheet.from.height + (fullH - sheet.from.height) * sheet.rise)
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: gap }
        opacity: Math.min(1, sheet.side * 3)
        Plate {
            anchors.fill: parent; size: "window"
            // By day glass has to stay lighter than what is behind it.
            fill: sheet.cfg.body === "glass" ? Qt.alpha(Skin.surface, Skin.glass) : sheet.cfg.body === "frost" ? Qt.alpha(Skin.surface2, .38) : Skin.surface
            line: Skin.rim
        }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onClicked: { pop.shut(); if (sheet.inside) { sheet.inside = null; sheet.trail = [] } } }
        DropArea { anchors.fill: parent; enabled: sheet.held !== null; onDropped: if (!sheet.now && sheet.held) sheet.move(sheet.held, "") }

        ColumnLayout {
            // The size it will have in the end, so nothing moves about on the way.
            anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 20 }
            width: body.fullW - 48; height: body.fullH - 38
            spacing: 14
            opacity: Math.max(0, sheet.rise * 3 - 2); visible: opacity > 0
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                C.TextField {
                    id: search
                    Layout.fillWidth: true; Layout.preferredHeight: 46
                    leftPadding: 46; rightPadding: 14
                    placeholderText: "Find a program or a security tool"; placeholderTextColor: Skin.muted
                    color: Skin.text; font.family: Skin.body; font.pixelSize: Skin.strong; selectionColor: Skin.sel
                    background: Plate { size: "button"; fill: Skin.bg; line: search.activeFocus ? Skin.line : Skin.border; Glyph { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 19; height: 19; name: "search"; color: Skin.muted } }
                    onTextChanged: { found.currentIndex = 0; pop.shut() }
                    Keys.onPressed: e => {
                        if (e.key === Qt.Key_Escape) { if (pop.visible) pop.shut(); else if (text) text = ""; else if (sheet.inside) sheet.out(); else sheet.close() }
                        else if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && sheet.hits.length) sheet.start(sheet.hits[found.currentIndex] || sheet.hits[0]);
                        else if (text && e.key === Qt.Key_Down) found.moveCurrentIndexDown();
                        else if (text && e.key === Qt.Key_Up) found.moveCurrentIndexUp();
                        else if (text && e.key === Qt.Key_Right) found.moveCurrentIndexRight();
                        else if (text && e.key === Qt.Key_Left) found.moveCurrentIndexLeft();
                        else return;
                        e.accepted = true;
                    }
                }
                Chip { glyph: "folder"; text: "Folders"; on: !sheet.all; implicitHeight: 46; onClicked: { sheet.all = false; sheet.cfg.open = "folders" } }
                Chip { glyph: "grid"; text: "All"; on: sheet.all; implicitHeight: 46; onClicked: { sheet.all = true; sheet.cfg.open = "all" } }
                Chip { glyph: "gear"; implicitHeight: 46; onClicked: { sheet.sh.run("sudosoc-settings Dock"); sheet.close() } }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                Flickable {
                    id: home
                    anchors.fill: parent; clip: true
                    visible: !search.text && !sheet.all
                    contentHeight: stack.height; boundsBehavior: Flickable.StopAtBounds; interactive: sheet.held === null
                    C.ScrollBar.vertical: Bar {}
                    Column {
                        id: stack
                        // As many columns as fit, and what is left over goes to both sides.
                        readonly property int cols: Math.max(1, Math.floor((home.width - 14) / sheet.tw))
                        readonly property int gap: Math.floor((home.width - 14 - cols * sheet.tw) / Math.max(1, cols - 1))
                        width: home.width - 14; spacing: 10
                        Head { visible: sheet.cfg.often === true && sheet.often.length > 0; text: "Often used" }
                        Grid { visible: sheet.cfg.often === true; columns: stack.cols; columnSpacing: stack.gap; Repeater { model: sheet.often.slice(0, stack.cols); Tile { required property var modelData; a: modelData } } }
                        Head { visible: sheet.sorted.folders.length > 0; text: "Programs" }
                        Grid { columns: stack.cols; columnSpacing: stack.gap; Repeater { model: sheet.sorted.folders.concat(sheet.sorted.loose); Tile { required property var modelData; a: modelData } } }
                        Head { visible: sheet.disciplines.length > 0; text: "Security tools" }
                        Grid { columns: stack.cols; columnSpacing: stack.gap; Repeater { model: sheet.disciplines; Tile { required property var modelData; a: modelData } } }
                    }
                }
                GridView {
                    id: found
                    anchors.fill: parent; clip: true
                    visible: search.text !== "" || sheet.all
                    model: !visible ? [] : search.text ? sheet.hits : sheet.programs
                    cellWidth: Math.floor((width - 14) / Math.max(1, Math.floor((width - 14) / sheet.tw))); cellHeight: sheet.th
                    boundsBehavior: Flickable.StopAtBounds; interactive: sheet.held === null
                    C.ScrollBar.vertical: Bar {}
                    delegate: Item { required property var modelData; required property int index; width: found.cellWidth; height: found.cellHeight; Tile { anchors.horizontalCenter: parent.horizontalCenter; a: parent.modelData; here: search.text !== "" && found.currentIndex === parent.index } }
                    Text { anchors.centerIn: parent; visible: found.count === 0; text: "Nothing matches \u201C" + search.text + "\u201D."; color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.word }
                }
            }
        }

        // ------------------------------------------------ an open folder
        Item {
            id: room
            anchors.fill: parent
            visible: opacity > 0; opacity: sheet.now && !search.text ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Skin.quick } }
            Rectangle { anchors { fill: parent; margins: 2 } color: Skin.bg; opacity: .72 }
            MouseArea { anchors.fill: parent; onClicked: { sheet.inside = null; sheet.trail = [] } onWheel: e => e.accepted = true }
            DropArea { anchors.fill: parent; enabled: sheet.held !== null; onDropped: if (sheet.held) { sheet.move(sheet.held, ""); sheet.inside = null } }
            Plate {
                id: pack
                property var f: null                        // stays while it fades
                Connections { target: sheet; function onNowChanged() { if (sheet.now) pack.f = sheet.now } }
                anchors.centerIn: parent
                width: Math.min(parent.width - 60, 6 * sheet.tw + 60); height: Math.min(parent.height - 50, 470); size: "window"; fill: Skin.surface2; line: Skin.border
                scale: sheet.now ? 1 : .82
                Behavior on scale { NumberAnimation { duration: Skin.calm; easing.type: Easing.OutBack } }
                MouseArea { anchors.fill: parent; onClicked: { pop.shut(); search.forceActiveFocus() } }
                DropArea { anchors.fill: parent; enabled: sheet.held !== null && !!sheet.now && !sheet.now.tab }        // back where it was
                readonly property var items: !f ? [] : f.tab ? (f.kids.length ? f.kids : f.tools.filter(n => sheet.data_.tools[n]).map(n => sheet.tool(n, f.glyph)).sort((a, b) => b.have - a.have)) : f.apps
                ColumnLayout {
                    anchors { fill: parent; margins: 20 }
                    spacing: 10
                    RowLayout {
                        spacing: 10
                        Chip { visible: sheet.trail.length > 0; glyph: "left"; onClicked: sheet.out() }
                        Chip { glyph: pack.f ? pack.f.glyph : ""; on: sheet.picking; enabled: !!pack.f && !pack.f.tab; onClicked: sheet.picking = !sheet.picking }
                        TextInput {
                            id: word
                            Layout.fillWidth: true
                            text: pack.f ? pack.f.name : ""; readOnly: !pack.f || !!pack.f.tab; maximumLength: 30; clip: true
                            color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.title; font.weight: Font.DemiBold; selectionColor: Skin.sel; selectByMouse: true
                            onEditingFinished: if (pack.f && !pack.f.tab && text.trim() !== pack.f.name) sheet.rename(pack.f, text.trim())
                            Keys.onEscapePressed: sheet.out()
                            onAccepted: search.forceActiveFocus()
                            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: -4 } height: 1; color: parent.activeFocus ? Skin.line : Skin.border; visible: !parent.readOnly }
                        }
                        Text { text: pack.items.length; color: Skin.muted; font.family: Skin.head; font.pixelSize: Skin.word }
                        Chip { glyph: "cancel"; onClicked: { sheet.inside = null; sheet.trail = [] } }
                    }
                    GridView {
                        id: things
                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                        visible: !sheet.picking
                        model: pack.items
                        cellWidth: Math.floor((width - 14) / Math.max(1, Math.floor((width - 14) / sheet.tw))); cellHeight: sheet.th
                        boundsBehavior: Flickable.StopAtBounds; interactive: sheet.held === null
                        C.ScrollBar.vertical: Bar {}
                        delegate: Item { required property var modelData; width: things.cellWidth; height: things.cellHeight; Tile { anchors.horizontalCenter: parent.horizontalCenter; a: parent.modelData } }
                        Text { anchors.centerIn: parent; visible: things.count === 0; text: "Empty. Drag programs here."; color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.word }
                    }
                    GridView {
                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                        visible: sheet.picking; model: visible ? Object.keys(Glyphs.PATHS).sort() : []
                        cellWidth: 58; cellHeight: 54
                        C.ScrollBar.vertical: Bar {}
                        delegate: MouseArea {
                            required property string modelData
                            width: 54; height: 50; hoverEnabled: true
                            onClicked: { sheet.draw(pack.f, modelData); sheet.picking = false }
                            Rectangle { anchors.fill: parent; radius: Skin.rb; color: Skin.sel; visible: parent.containsMouse }
                            Glyph { anchors.centerIn: parent; name: parent.modelData }
                        }
                    }
                    Text { visible: !!pack.f && !pack.f.tab; text: "Drag one out to take it from the folder"; color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.small }
                }
            }
        }
    }

    // what is under the pointer while dragging
    Item {
        id: ghost
        width: sheet.pic; height: width; z: 50
        visible: sheet.held !== null
        Drag.active: visible; Drag.hotSpot.x: width / 2; Drag.hotSpot.y: height / 2; Drag.dragType: Drag.Internal
        Kirigami.Icon { anchors.fill: parent; source: sheet.held && sheet.held.icon || ""; opacity: .9 }
    }

    // a short list beside the pointer
    Plate {
        id: pop
        property var items: []
        function at(p, l) { items = l; x = Math.min(sheet.width - width - 10, p.x); y = Math.min(sheet.height - rows.height - 24, p.y); visible = true }
        function shut() { visible = false }
        visible: false; z: 60; size: "button"; fill: Skin.bg; line: Skin.border
        width: 234; height: rows.height + 14
        Column {
            id: rows
            x: 1; y: 7; width: parent.width - 2
            Repeater {
                model: pop.items
                MouseArea {
                    id: it
                    required property var modelData
                    width: rows.width; height: 34; hoverEnabled: true
                    onClicked: { const act = modelData[2]; pop.shut(); act() }
                    Rectangle { anchors.fill: parent; radius: Skin.rb; color: Skin.sel; visible: it.containsMouse }
                    Glyph { x: 13; anchors.verticalCenter: parent.verticalCenter; width: 17; height: 17; name: it.modelData[1]; color: it.containsMouse ? Skin.text : Skin.muted }
                    Text { x: 42; anchors.verticalCenter: parent.verticalCenter; text: it.modelData[0]; color: Skin.text; font.family: Skin.body; font.pixelSize: Skin.word }
                }
            }
        }
    }
}
