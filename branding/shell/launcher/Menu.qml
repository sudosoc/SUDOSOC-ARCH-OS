import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
import org.kde.plasma.extras as Extras
import "skin.js" as Skin
import "glyphs.js" as Glyphs
import "settings.js" as Settings
import "tree.js" as Tree

Item {
    id: menu
    required property var host
    required property var apps
    required property var runners
    required property var session
    required property var sh
    readonly property var cfg: host.cfg
    Layout.preferredWidth: cfg.width; Layout.preferredHeight: cfg.height
    // Plasma remembers the size of a popup by itself; ours is the one that counts.
    Layout.minimumWidth: cfg.width; Layout.minimumHeight: cfg.height; Layout.maximumWidth: cfg.width; Layout.maximumHeight: cfg.height

    property string at: cfg.start               // the tab in front
    property bool editing: false
    property string face: "tab"                 // which card of the editor: tab title layout
    property bool adding: false                 // choosing what goes into the tab
    property bool drawing: false                // choosing its picture
    property var giving: null                   // a program looking for a tab
    property var programs: []                   // {row, name, icon, id, from}
    readonly property bool searching: search.text.length > 0 && !adding
    readonly property var source: apps.count > 0 ? apps.modelForRow(0) : null
    readonly property var pinned: Array.from(cfg.pinned)
    readonly property var hidden: Array.from(cfg.hidden)
    readonly property var off: Array.from(cfg.rail)
    readonly property var state_: Tree.read(cfg.tabs)
    readonly property var tools: host.data_.tools || ({})
    readonly property var tree: Tree.build(state_, host.data_)
    readonly property var node: tree.nodes[at] || tree.nodes["all"]
    readonly property var rail: Tree.rows(tree, Array.from(cfg.open), off, editing)
    readonly property bool cards: !adding && (cfg.view === "list" || node.kind === "tools")

    // ------------------------------------------------ what there is to show
    readonly property var homes: {              // the picture a tool has wherever it stands
        const h = {};
        for (const id in tree.nodes) for (const k of tree.nodes[id].tools) if (!h[k]) h[k] = tree.nodes[id].glyph;
        return h;
    }
    function program(id) { return programs.find(a => a.id === id) }
    function tool(name, glyph) {
        const t = tools[name];
        if (!t) return null;
        const p = t[2] ? programs.find(a => a.id.endsWith(t[2])) : null;
        return { id: "pkg:" + name, tool: name, name: p ? p.name : name, about: t[0], have: t[1] === 1, icon: p ? p.icon : "", glyph: glyph || homes[name] || "terminal" };
    }
    function thing(id, glyph) { return id.startsWith("pkg:") ? tool(id.slice(4), glyph) : program(id) }
    function folder(id) {
        const n = tree.nodes[id];
        return { id: "tab:" + id, folder: id, name: n.name, glyph: n.glyph, n: number(id), about: (tree.kids[id] || []).map(k => tree.nodes[k].name).join(", ") || number(id) + " inside" };
    }
    readonly property var many: {               // how many each tab holds
        const c = { all: 0, linux: 0, windows: 0, android: 0, pinned: pinned.length, settings: Settings.LIST.length };
        for (const a of programs) if (!hidden.includes(a.id)) { c.all++; c[a.from]++ }
        const count = id => {
            const n = tree.nodes[id];
            let k = n.kind === "tools" ? n.tools.filter(x => !n.hide.includes("pkg:" + x) && (!cfg.mine || tools[x] && tools[x][1])).length : (c[id] || 0);
            k += n.add.length;
            for (const x of (tree.kids[id] || [])) k += count(x);
            c[id] = k;
            return k;
        };
        for (const id of tree.kids[""]) count(id);
        return c;
    }
    function number(id) { return many[id] || 0 }
    readonly property var shown: {
        const n = node, seen = id => editing || !n.hide.includes(id);
        if (adding) {
            const w = search.text.toLowerCase(), fits = a => a.name.toLowerCase().includes(w) || (a.about || "").toLowerCase().includes(w);
            const l = programs.filter(fits);
            return w.length > 1 ? l.concat(Object.keys(tools).filter(k => k.includes(w) || tools[k][0].toLowerCase().includes(w)).map(k => tool(k))) : l;
        }
        if (n.id === "settings") return Settings.LIST;
        let l = (tree.kids[n.id] || []).filter(k => editing || !off.includes(k)).map(folder);
        if (n.id === "pinned") l = l.concat(pinned.map(i => thing(i)));
        else if (n.kind === "tools") {
            const g = n.tools.map(k => tool(k, n.glyph)).filter(a => a && seen(a.id) && (!cfg.mine || a.have));
            l = l.concat(g.filter(a => a.have), g.filter(a => !a.have));
        } else if (n.kind !== "own") l = l.concat(programs.filter(a => (editing || !hidden.includes(a.id)) && (n.id === "all" || a.from === n.id)));
        return l.concat(n.add.map(i => thing(i))).filter(a => a);
    }

    // ------------------------------------------------------ doing things
    function clean(s) { return String(s).replace(/[^\w.@+-]/g, "") }
    // The name of the .desktop file, and nothing a shell could trip on.
    function file(a) { return clean(a.id.replace(/^applications:/, "")) }
    function launch(model, row) { model.trigger(row, "", null); host.expanded = false }
    function open(a) {
        if (adding) put(node.id, a.id);
        else if (a.folder) go(a.folder);
        else if (a.go) sh.run("sudosoc-settings '" + a.go + "'");
        else if (a.tool) sh.run("sudosoc-menu run " + clean(a.tool));
        else launch(source, a.row);
    }
    function go(id) {
        search.text = ""; adding = false; drawing = false;
        at = id;
        const l = Tree.path(tree, id).map(n => n.id), all = Array.from(cfg.open);
        // Its parents open so that it can be seen.
        for (const k of l.slice(0, -1)) if (!all.includes(k)) all.push(k);
        cfg.open = all;
        grid.currentIndex = 0; search.forceActiveFocus();
        Qt.callLater(see);
    }
    function see() { const i = rail.findIndex(r => r.id === node.id); if (i >= 0) list.positionViewAtIndex(i, ListView.Contain) }
    // The row that was clicked is gone as soon as the column changes, so all of
    // it is read first. The column stays where it was scrolled to.
    function tap(r, was) {
        const y = list.contentY;
        if (r.has && (was || !r.open)) fold(r.id);
        if (!was) go(r.id);
        Qt.callLater(() => { list.contentY = Math.max(0, Math.min(y, list.contentHeight - list.height)); see() });
    }
    function fold(id) {
        const mates = tree.kids[tree.nodes[id].up], l = Array.from(cfg.open), was = l.includes(id);
        // One open tab at each level, or the column runs out of room.
        cfg.open = l.filter(k => !mates.includes(k)).concat(was ? [] : [id]);
    }
    function toggle(key, id) {
        const l = Array.from(cfg[key]), i = l.indexOf(id);
        if (i < 0) l.push(id); else l.splice(i, 1);
        cfg[key] = l;
    }
    function save(change) { const s = Tree.read(cfg.tabs); change(s); cfg.tabs = JSON.stringify(s) }
    function edit(id, change) {
        save(s => {
            const mine = s.own.find(o => o.id === id), e = s.edit[id] = s.edit[id] || {};
            change(e, mine);
            for (const k in e) if (!e[k] || Array.isArray(e[k]) && !e[k].length) delete e[k];
            if (!Object.keys(e).length) delete s.edit[id];
        });
    }
    function name_(id, v) { edit(id, (e, mine) => { if (mine) mine.name = v || "New tab"; else e.name = v }) }
    function draw(id, v) { edit(id, (e, mine) => { if (mine) mine.glyph = v; else e.glyph = v }) }
    function put(id, a) {
        if (id === "pinned") return toggle("pinned", a);
        const n = tree.nodes[id];
        edit(id, e => {
            const own = n.kind === "tools" && a.startsWith("pkg:") && n.tools.includes(a.slice(4)), l = own ? "hide" : "add";
            const v = e[l] = e[l] || [], i = v.indexOf(a);
            if (i < 0) v.push(a); else v.splice(i, 1);
        });
    }
    function has(n, a) { return n.id === "pinned" ? pinned.includes(a) : n.add.includes(a) || n.kind === "tools" && a.startsWith("pkg:") && n.tools.includes(a.slice(4)) && !n.hide.includes(a) }
    function make(up) {
        const id = "my-" + Date.now().toString(36);
        save(s => { s.own.push({ id: id, up: up, name: "New tab", glyph: "folder" }); if (s.order[up]) s.order[up].push(id) });
        go(id); face = "tab"; Qt.callLater(naming);
    }
    function naming() { if (editor.item) { editor.item.label.forceActiveFocus(); editor.item.label.selectAll() } }
    function drop(id) {
        const gone = [id].concat(Tree.under(tree, id)), up = tree.nodes[id].up;
        save(s => { s.own = s.own.filter(o => !gone.includes(o.id)); for (const g of gone) { delete s.edit[g]; delete s.order[g] } });
        go(up || "all");
    }
    function shift(id, by) {
        const up = tree.nodes[id].up, l = tree.kids[up].slice(), i = l.indexOf(id), to = i + by;
        if (to < 0 || to >= l.length) return;
        l.splice(i, 1); l.splice(to, 0, id);
        save(s => { s.order[up] = l });
    }
    function step(a, by) {                      // inside a tab, or among the pins
        const pins = node.id === "pinned", l = (pins ? pinned : node.add).slice(), i = l.indexOf(a), to = i + by;
        if (i < 0 || to < 0 || to >= l.length) return;
        l.splice(i, 1); l.splice(to, 0, a);
        if (pins) cfg.pinned = l; else edit(node.id, e => { e.add = l });
    }

    Connections {
        target: menu.host
        function onExpandedChanged() {
            if (!menu.host.expanded) return;
            menu.editing = menu.adding = menu.drawing = false; menu.giving = null;
            search.text = ""; menu.at = menu.cfg.start; grid.currentIndex = 0; search.forceActiveFocus();
        }
    }
    onEditingChanged: { adding = drawing = false; face = "tab"; search.text = "" }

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
            const l = [];
            for (let i = 0; i < probe.count; ++i) {
                const o = probe.objectAt(i);
                if (o) l.push({ row: o.index, name: o.display, icon: o.decoration, id: o.favoriteId, from: menu.host.origin(o.favoriteId) });
            }
            menu.programs = l;
        }
    }

    Extras.Menu {
        id: ctx
        property var a: ({})
        readonly property bool app: !a.tool
        readonly property bool pin: menu.pinned.includes(a.id)
        readonly property bool mine: menu.node.id === "pinned" || menu.node.add.includes(a.id)
        function at(a, item, x, y) { ctx.a = a; visualParent = item; open(x, y) }
        Extras.MenuItem { text: ctx.app || ctx.a.have ? "Open" : "Get it"; icon: ctx.app || ctx.a.have ? "document-open" : "download"; onClicked: menu.open(ctx.a) }
        Extras.MenuItem { text: "Open on the stronger graphics card"; icon: "video-display"; visible: ctx.app && menu.host.data_.strong === true; onClicked: menu.sh.run("sudosoc-menu strong " + menu.file(ctx.a)) }
        Extras.MenuItem { separator: true }
        Extras.MenuItem { text: ctx.pin ? "Unpin" : "Pin"; icon: ctx.pin ? "window-unpin" : "window-pin"; onClicked: menu.toggle("pinned", ctx.a.id) }
        Extras.MenuItem { text: "Add to a tab"; icon: "folder-new"; onClicked: menu.giving = ctx.a }
        Extras.MenuItem { text: "Move left"; icon: "go-previous"; visible: ctx.mine; onClicked: menu.step(ctx.a.id, -1) }
        Extras.MenuItem { text: "Move right"; icon: "go-next"; visible: ctx.mine; onClicked: menu.step(ctx.a.id, 1) }
        Extras.MenuItem { text: "Take out of this tab"; icon: "list-remove"; visible: ctx.mine && menu.node.id !== "pinned" || menu.node.kind === "tools" && !ctx.app; onClicked: menu.put(menu.node.id, ctx.a.id) }
        Extras.MenuItem { separator: true }
        Extras.MenuItem {
            text: "Add to the dock"; icon: "list-add"; visible: ctx.app || ctx.a.have === true
            onClicked: menu.sh.run(ctx.app ? "sudosoc-dock add " + menu.file(ctx.a) : "sudosoc-dock action " + menu.clean(ctx.a.tool) + " 'sudosoc-menu run " + menu.clean(ctx.a.tool) + "' --icon utilities-terminal")
        }
        Extras.MenuItem { text: "Put on the desktop"; icon: "user-desktop"; visible: ctx.app; onClicked: menu.sh.run("sudosoc-dock desktop " + menu.file(ctx.a)) }
        Extras.MenuItem { text: menu.hidden.includes(ctx.a.id) ? "Show in the menu" : "Hide from the menu"; icon: menu.hidden.includes(ctx.a.id) ? "view-visible" : "view-hidden"; visible: ctx.app; onClicked: menu.toggle("hidden", ctx.a.id) }
        Extras.MenuItem { separator: true }
        Extras.MenuItem { text: "Name, icon and command"; icon: "document-edit"; visible: ctx.app; onClicked: menu.sh.run("sudosoc-menu edit " + menu.file(ctx.a)) }
        Extras.MenuItem { text: ctx.app ? "Details and removal" : "Its page in Arsenal"; icon: "sudosoc-arsenal"; onClicked: menu.sh.run("sudosoc-arsenal " + (ctx.app ? "desktop:" + menu.file(ctx.a) : "pkg:" + menu.clean(ctx.a.tool))) }
    }

    // ---------------------------------------------------------- pieces
    component Mini: MouseArea {
        id: mi
        property string name
        property bool on: true
        property string says
        width: 24; height: 24; hoverEnabled: true
        Accessible.role: Accessible.Button; Accessible.name: says || name
        Rectangle { anchors.fill: parent; color: mi.containsMouse ? Skin.accent : Skin.bg; opacity: .92; border.color: Skin.border }
        Glyph { anchors.centerIn: parent; width: 15; height: 15; name: mi.name; weight: 2; color: mi.containsMouse ? "#FFFFFF" : mi.on ? Skin.text : Skin.muted; opacity: mi.on ? 1 : .45 }
        Hint { text: mi.says; visible: mi.says !== "" && mi.containsMouse }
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
    component Tick: MouseArea {
        id: tk
        property bool on
        width: 22; height: 22; hoverEnabled: true
        Plate { anchors.fill: parent; cut: 5; slash: false; fill: tk.on ? Skin.accent : Skin.bg; line: tk.containsMouse || tk.on ? Skin.line : Skin.muted }
        Glyph { anchors.centerIn: parent; width: 14; height: 14; name: "tick"; weight: 3; color: "#FFFFFF"; visible: tk.on }
    }
    component Say: Text { color: Skin.muted; font.family: Skin.body; font.pixelSize: 13; textFormat: Text.PlainText; verticalAlignment: Text.AlignVCenter }
    component Chip: MouseArea {
        id: ch
        property string text
        property string glyph
        property bool on: false
        implicitWidth: line.width + 22; implicitHeight: 30; hoverEnabled: true
        opacity: enabled ? 1 : .4
        Accessible.role: Accessible.Button; Accessible.name: text
        Rectangle { anchors.fill: parent; color: ch.on ? Skin.deep : ch.containsMouse ? Skin.surface2 : "transparent"; border.color: ch.on || ch.containsMouse ? Skin.line : Skin.border }
        Row {
            id: line
            anchors.centerIn: parent; spacing: 7
            Glyph { visible: ch.glyph !== ""; name: ch.glyph; width: 15; height: 15; weight: 2; color: ch.on ? Skin.seltext : Skin.text; anchors.verticalCenter: parent.verticalCenter }
            Text { visible: ch.text !== ""; text: ch.text; color: ch.on ? Skin.seltext : Skin.text; font.family: Skin.body; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter }
        }
        property string says
        Hint { text: ch.says; visible: ch.says !== "" && ch.containsMouse }
    }
    component Pick: Row {               // one of several
        id: pk
        property var of
        property string key
        spacing: 6
        Repeater { model: pk.of; Chip { required property var modelData; text: modelData[1]; on: menu.cfg[pk.key] === modelData[0]; onClicked: menu.cfg[pk.key] = modelData[0] } }
    }
    component Slide: C.Slider {
        id: sl
        property string key
        stepSize: 8; snapMode: C.Slider.SnapAlways; implicitWidth: 120; implicitHeight: 24
        value: menu.cfg[key]
        onPressedChanged: if (!pressed) menu.cfg[key] = value      // the window follows when it is let go
        background: Rectangle { x: sl.leftPadding; y: sl.height / 2 - 1; width: sl.availableWidth; height: 3; color: Skin.border; Rectangle { width: sl.visualPosition * parent.width; height: 3; color: Skin.line } }
        handle: Rectangle { x: sl.leftPadding + sl.visualPosition * (sl.availableWidth - width); y: sl.height / 2 - 9; width: 9; height: 18; color: Skin.text }
    }
    component Field: C.TextField {
        id: fd
        implicitHeight: 32; leftPadding: 10; rightPadding: 10
        color: Skin.text; placeholderTextColor: Skin.muted; font.family: Skin.body; font.pixelSize: 14; selectionColor: Skin.deep; selectedTextColor: Skin.seltext
        background: Plate { cut: 6; slash: false; fill: Skin.bg; line: fd.activeFocus ? Skin.line : Skin.border }
    }

    RowLayout {
        anchors.fill: parent; spacing: 0
        // ------------------------------------------------------- the column
        Item {
            Layout.preferredWidth: 236; Layout.fillHeight: true
            KCoreAddons.KUser { id: me }
            ColumnLayout {
                anchors { fill: parent; rightMargin: 12 }
                spacing: 2
                Title {
                    id: title
                    Layout.fillWidth: true; Layout.leftMargin: 14; Layout.topMargin: 12; Layout.bottomMargin: visible ? 14 : 0
                    mode: menu.cfg.title; words: mode === "user" ? me.fullName || me.loginName : menu.cfg.text || "SUDOSOC"
                    effect: menu.cfg.effect; again: menu.cfg.again; letters: menu.cfg.letters; live: menu.host.expanded
                }
                ListView {
                    id: list
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    boundsBehavior: Flickable.StopAtBounds; interactive: contentHeight > height
                    model: menu.rail
                    C.ScrollBar.vertical: C.ScrollBar { id: thin; width: 5; policy: size < 1 ? C.ScrollBar.AlwaysOn : C.ScrollBar.AlwaysOff; contentItem: Rectangle { implicitWidth: 5; color: thin.pressed || thin.hovered ? Skin.text : Skin.border } background: null }
                    delegate: MouseArea {
                        id: row
                        required property var modelData
                        readonly property var n: menu.tree.nodes[modelData.id] || ({ name: "", glyph: "", id: "" })
                        readonly property bool on: menu.node.id === n.id && !menu.searching
                        readonly property bool gone: menu.off.includes(n.id)
                        readonly property int left_: 14 + modelData.deep * 16
                        width: ListView.view.width; height: modelData.deep ? 34 : 42
                        hoverEnabled: true; opacity: gone ? .45 : 1
                        Accessible.role: Accessible.Button; Accessible.name: n.name
                        onClicked: menu.tap(modelData, on)
                        Rectangle { anchors.fill: parent; color: row.on ? Skin.deep : Skin.surface2; opacity: row.on ? 1 : row.containsMouse ? .9 : 0 }
                        Rectangle { width: 3; height: parent.height; color: Skin.line; visible: row.on }
                        Rectangle { visible: row.modelData.deep > 0; x: row.left_ - 7; width: 1; height: parent.height; color: Skin.border }
                        Glyph { x: row.left_ + 2; width: row.modelData.deep ? 17 : 21; height: width; anchors.verticalCenter: parent.verticalCenter; name: row.n.glyph; color: row.on ? Skin.seltext : row.modelData.deep ? Skin.muted : Skin.text }
                        Text {
                            anchors { left: parent.left; leftMargin: row.left_ + (row.modelData.deep ? 28 : 34); right: end.left; rightMargin: 6; verticalCenter: parent.verticalCenter }
                            text: row.n.name; textFormat: Text.PlainText; elide: Text.ElideRight; color: row.on ? Skin.seltext : Skin.text
                            font.family: Skin.head; font.pixelSize: row.modelData.deep ? 14 : 16; font.weight: row.on ? Font.DemiBold : Font.Medium
                        }
                        Row {
                            id: end
                            anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter }
                            spacing: 6
                            Text { visible: menu.cfg.counts && !menu.editing; text: menu.number(row.n.id); color: Skin.muted; font.family: Skin.head; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter }
                            Glyph { visible: row.modelData.has; width: 12; height: 12; weight: 2.4; name: row.modelData.open ? "down" : "right"; color: Skin.muted; anchors.verticalCenter: parent.verticalCenter }
                            Tick { visible: menu.editing && row.n.id !== "all"; on: !row.gone; onClicked: menu.toggle("rail", row.n.id) }
                        }
                    }
                }
                Chip { visible: menu.editing; Layout.fillWidth: true; Layout.topMargin: 6; glyph: "plus"; text: "New tab"; onClicked: menu.make("") }
                MouseArea {
                    id: who
                    Layout.fillWidth: true; Layout.topMargin: 6; implicitHeight: 46; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    Accessible.role: Accessible.Button; Accessible.name: "Change your picture"
                    onClicked: menu.sh.run("sudosoc-settings Picture")
                    Rectangle { anchors.fill: parent; color: Skin.surface2; opacity: who.containsMouse ? .9 : 0 }
                    // Read again each time the menu opens: a new picture has the old one's name.
                    Kirigami.ShadowedImage {
                        id: photo
                        x: 12; width: 34; height: 34; radius: 17; anchors.verticalCenter: parent.verticalCenter
                        source: menu.host.expanded ? me.faceIconUrl : ""; asynchronous: true; sourceSize: Qt.size(68, 68); fillMode: Image.PreserveAspectCrop
                        color: Skin.deep; border { width: 1; color: who.containsMouse ? Skin.line : Skin.border }
                    }
                    Text { anchors.centerIn: photo; visible: photo.status !== Image.Ready; text: (me.fullName || me.loginName).charAt(0).toUpperCase(); color: Skin.text; font.family: Skin.head; font.pixelSize: 16; font.weight: Font.DemiBold }
                    Text { anchors { left: photo.right; leftMargin: 10; right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } text: me.fullName || me.loginName; elide: Text.ElideRight; color: Skin.text; font.family: Skin.head; font.pixelSize: 15; font.weight: Font.Medium }
                }
                MouseArea {
                    id: pencil
                    Layout.fillWidth: true; Layout.topMargin: 2; implicitHeight: 34; hoverEnabled: true
                    Accessible.role: Accessible.Button; Accessible.name: words.text
                    onClicked: menu.editing = !menu.editing
                    Rectangle { anchors.fill: parent; color: menu.editing ? Skin.accent : Skin.surface2; opacity: menu.editing ? 1 : pencil.containsMouse ? .9 : 0 }
                    Glyph { x: 18; width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter; name: menu.editing ? "tick" : "edit"; color: menu.editing ? "#FFFFFF" : Skin.muted }
                    Text { id: words; anchors { left: parent.left; leftMargin: 56; verticalCenter: parent.verticalCenter } text: menu.editing ? "Done" : "Change this menu"; color: menu.editing ? "#FFFFFF" : Skin.muted; font.family: Skin.head; font.pixelSize: 14; font.weight: Font.Medium }
                }
                Row {
                    Layout.leftMargin: 8; Layout.topMargin: 6; Layout.bottomMargin: 8; spacing: -2
                    SlantButton { width: 54; height: 34; glyph: "lock"; label: "Lock"; onClicked: { menu.host.expanded = false; menu.session.lock() } }
                    SlantButton { width: 54; height: 34; glyph: "sleep"; label: "Sleep"; visible: menu.session.canSuspend; onClicked: { menu.host.expanded = false; menu.session.suspend() } }
                    SlantButton { width: 54; height: 34; glyph: "restart"; label: "Restart"; onClicked: { menu.host.expanded = false; menu.session.requestReboot() } }
                    SlantButton { width: 54; height: 34; glyph: "power"; label: "Shut down"; onClicked: { menu.host.expanded = false; menu.session.requestShutdown() } }
                }
            }
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Skin.border; opacity: .6 }
        }
        // --------------------------------------------------------- the page
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.leftMargin: 14
            spacing: 10
            C.TextField {
                id: search
                Layout.fillWidth: true; Layout.topMargin: 6; Layout.rightMargin: 6; Layout.preferredHeight: 46
                leftPadding: 46; rightPadding: 14
                placeholderText: menu.adding ? "Find what goes into " + menu.node.name : "Search programs, tools, files and settings"; placeholderTextColor: Skin.muted
                color: Skin.text; font.family: Skin.body; font.pixelSize: 16; selectionColor: Skin.deep
                background: Plate { cut: 10; fill: Skin.bg; line: search.activeFocus ? Skin.line : Skin.border; Glyph { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 19; height: 19; name: "search"; color: Skin.muted } }
                onTextChanged: { menu.runners.query = menu.adding ? "" : text; results.currentIndex = 0; if (menu.adding) grid.currentIndex = 0 }
                Keys.onPressed: e => {
                    const s = menu.searching, v = s ? results : grid;
                    if (e.key === Qt.Key_Down) { s ? v.incrementCurrentIndex() : v.moveCurrentIndexDown() }
                    else if (e.key === Qt.Key_Up) { s ? v.decrementCurrentIndex() : v.moveCurrentIndexUp() }
                    else if (e.key === Qt.Key_Right && !s && !text) v.moveCurrentIndexRight();
                    else if (e.key === Qt.Key_Left && !s && !text) v.moveCurrentIndexLeft();
                    else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { if (v.currentItem) v.currentItem.open(); else if (s && found.count) menu.open(found.itemAt(0).modelData) }
                    else if (e.key === Qt.Key_Escape) { if (text) text = ""; else if (menu.adding) menu.adding = false; else menu.host.expanded = false }
                    else return;
                    e.accepted = true;
                }
            }
            // where one is, and whether to show what is not installed
            RowLayout {
                visible: !menu.searching && !menu.editing && (menu.node.up !== "" || menu.node.kind === "tools")
                Layout.fillWidth: true; Layout.rightMargin: 6; spacing: 8
                Repeater {
                    model: Tree.path(menu.tree, menu.node.id)
                    Row {
                        required property var modelData
                        required property int index
                        spacing: 8
                        Glyph { visible: parent.index > 0; name: "right"; width: 11; height: 11; weight: 2.4; color: Skin.line; anchors.verticalCenter: parent.verticalCenter }
                        Text {
                            text: parent.modelData.name; textFormat: Text.PlainText; font.family: Skin.head; font.pixelSize: 15; font.weight: Font.Medium
                            color: parent.modelData.id === menu.node.id ? Skin.text : crumb.containsMouse ? Skin.line : Skin.muted
                            MouseArea { id: crumb; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.go(parent.parent.modelData.id) }
                        }
                    }
                }
                Item { Layout.fillWidth: true }
                Chip { visible: menu.node.kind === "tools"; glyph: menu.cfg.mine ? "tick" : "download"; text: menu.cfg.mine ? "Installed only" : "All tools"; on: menu.cfg.mine; onClicked: menu.cfg.mine = !menu.cfg.mine }
            }
            // ----------------------------------------------------- the editor
            Loader {
                id: editor
                Layout.fillWidth: true; Layout.rightMargin: 6; Layout.preferredHeight: 128
                active: menu.editing; visible: active && !menu.adding
                sourceComponent: Item {
                property alias label: label
                Plate { anchors.fill: parent; cut: 10; fill: Skin.surface; line: Skin.border }
                ColumnLayout {
                    anchors { fill: parent; leftMargin: 16; rightMargin: 14; topMargin: 10; bottomMargin: 12 }
                    spacing: 10
                    RowLayout {
                        spacing: 6
                        Repeater { model: [["tab", "This tab"], ["title", "Title"], ["layout", "Layout"]]; Chip { required property var modelData; text: modelData[1]; on: menu.face === modelData[0]; onClicked: { menu.face = modelData[0]; menu.drawing = false } } }
                        Item { Layout.fillWidth: true }
                        Chip {
                            property bool sure: false
                            glyph: "undo"; text: sure ? "Everything back?" : "Start over"
                            onClicked: if (!sure) sure = true; else {
                                sure = false;
                                for (const [k, v] of [["tabs", ""], ["rail", []], ["open", []], ["title", "logo"], ["text", ""], ["effect", "scan"], ["again", true], ["letters", "normal"], ["view", "grid"], ["icon", 48], ["counts", true], ["width", 940], ["height", 640], ["start", "all"], ["mine", false]]) menu.cfg[k] = v;
                                menu.go("all");
                            }
                            onExited: sure = false
                        }
                    }
                    // this tab
                    RowLayout {
                        visible: menu.face === "tab"; spacing: 6
                        MouseArea {
                            implicitWidth: 34; implicitHeight: 34; hoverEnabled: true
                            onClicked: menu.drawing = !menu.drawing
                            Accessible.role: Accessible.Button; Accessible.name: "Its picture"
                            Rectangle { anchors.fill: parent; color: menu.drawing ? Skin.deep : Skin.bg; border.color: parent.containsMouse || menu.drawing ? Skin.line : Skin.border }
                            Glyph { anchors.centerIn: parent; width: 20; height: 20; name: menu.node.glyph }
                        }
                        Field {
                            id: label
                            Layout.fillWidth: true
                            text: menu.node.name; maximumLength: 40; placeholderText: menu.node.first
                            onEditingFinished: { const v = text.trim(); if (v !== menu.node.name) menu.name_(menu.node.id, v === menu.node.first && !menu.node.own ? "" : v) }
                            onAccepted: search.forceActiveFocus()
                        }
                        Mini { width: 32; height: 32; name: "up"; says: "Move up"; onClicked: menu.shift(menu.node.id, -1) }
                        Mini { width: 32; height: 32; name: "down"; says: "Move down"; onClicked: menu.shift(menu.node.id, 1) }
                        Mini { width: 32; height: 32; name: "undo"; says: "As it came"; visible: menu.node.changed && !menu.node.own; onClicked: menu.save(s => { delete s.edit[menu.node.id] }) }
                        Mini { width: 32; height: 32; name: "trash"; says: "Delete this tab"; visible: menu.node.own; onClicked: menu.drop(menu.node.id) }
                    }
                    RowLayout {
                        visible: menu.face === "tab"; spacing: 6
                        Chip { glyph: "plus"; text: "Put programs in it"; enabled: menu.node.id !== "settings"; onClicked: { menu.adding = true; menu.drawing = false; search.text = ""; search.forceActiveFocus() } }
                        Chip { glyph: "tabs"; text: "New tab inside"; enabled: !["settings", "pinned"].includes(menu.node.id); onClicked: menu.make(menu.node.id) }
                        Chip { glyph: "play"; text: menu.cfg.start === menu.node.id ? "The menu opens here" : "Open the menu here"; on: menu.cfg.start === menu.node.id; onClicked: menu.cfg.start = menu.node.id }
                        Item { Layout.fillWidth: true }
                    }
                    // the title
                    RowLayout {
                        visible: menu.face === "title"; spacing: 8
                        Say { text: "Show" }
                        Pick { key: "title"; of: [["logo", "Logo"], ["user", "My name"], ["text", "My words"], ["none", "Nothing"]] }
                        Field { Layout.fillWidth: true; visible: menu.cfg.title === "text"; text: menu.cfg.text; placeholderText: "What it says"; maximumLength: 24; onTextEdited: menu.cfg.text = text }
                        Pick { key: "letters"; visible: menu.cfg.title !== "none"; of: [["small", "S"], ["normal", "M"], ["large", "L"]] }
                        Item { Layout.fillWidth: menu.cfg.title !== "text" }
                    }
                    RowLayout {
                        visible: menu.face === "title"; spacing: 8; enabled: menu.cfg.title !== "none"
                        Say { text: "Motion" }
                        Pick { key: "effect"; of: [["none", "Still"], ["scan", "Scan"], ["type", "Type"], ["decode", "Decode"], ["glitch", "Glitch"], ["pulse", "Breathe"]] }
                        Chip { glyph: "restart"; text: "Again and again"; on: menu.cfg.again; onClicked: menu.cfg.again = !menu.cfg.again }
                        Item { Layout.fillWidth: true }
                    }
                    // the layout
                    RowLayout {
                        visible: menu.face === "layout"; spacing: 8
                        Pick { key: "view"; of: [["grid", "Pictures"], ["list", "Cards"]] }
                        Chip { text: "Numbers"; on: menu.cfg.counts; onClicked: menu.cfg.counts = !menu.cfg.counts }
                        Item { implicitWidth: 6 }
                        Say { text: "Icons" }
                        Slide { key: "icon"; from: 32; to: 80 }
                        Item { Layout.fillWidth: true }
                    }
                    RowLayout {
                        visible: menu.face === "layout"; spacing: 8
                        Say { text: "Width" }
                        Slide { key: "width"; from: 720; to: 1500; stepSize: 20; implicitWidth: 150 }
                        Say { text: "Height" }
                        Slide { key: "height"; from: 480; to: 1000; stepSize: 20; implicitWidth: 150 }
                        Item { Layout.fillWidth: true }
                    }
                }
                }
            }
            RowLayout {
                visible: menu.adding; Layout.fillWidth: true; Layout.rightMargin: 6; spacing: 10
                Say { Layout.fillWidth: true; elide: Text.ElideRight; text: "Click what belongs in " + menu.node.name + ". Type to find security tools too." }
                Chip { glyph: "tick"; text: "Done"; on: true; onClicked: { menu.adding = false; search.text = "" } }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                GridView {
                    id: grid
                    anchors.fill: parent; clip: true
                    visible: !menu.searching && !menu.drawing
                    model: menu.shown
                    readonly property int side: menu.cfg.icon
                    readonly property real room: width - 18
                    readonly property int least: menu.cards ? 270 : side + 74
                    cellWidth: Math.floor(room / Math.max(1, Math.floor(room / least))); cellHeight: menu.cards ? 66 : side + 68
                    boundsBehavior: Flickable.StopAtBounds
                    // Shrinking to a new list must not lose the place.
                    onModelChanged: if (currentIndex >= count) currentIndex = 0
                    C.ScrollBar.vertical: Bar {}
                    delegate: MouseArea {
                        id: cell
                        required property int index
                        required property var modelData
                        readonly property var a: modelData
                        readonly property bool gone: menu.hidden.includes(a.id) || menu.node.hide.includes(a.id) || !!a.folder && menu.off.includes(a.folder)
                        readonly property bool here: GridView.isCurrentItem
                        readonly property bool lacks: !!a.tool && !a.have
                        readonly property bool in_: menu.adding && menu.has(menu.node, a.id)
                        width: grid.cellWidth; height: grid.cellHeight
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onEntered: grid.currentIndex = index
                        Accessible.role: Accessible.Button; Accessible.name: a.name
                        function open() { menu.open(a) }
                        onClicked: e => {
                            if (e.button === Qt.RightButton) { if (!a.go && !a.folder) ctx.at(a, cell, e.x, e.y) }
                            else if (!menu.editing || a.go || a.folder || menu.adding) open();
                        }
                        Plate { anchors { fill: parent; margins: 3 } cut: 10; visible: cell.here || menu.cards || !!cell.a.folder || cell.in_; slash: cell.here || cell.in_; fill: cell.here || cell.in_ ? Skin.deep : Skin.surface2; line: cell.in_ ? Skin.line : "transparent"; opacity: cell.here || cell.in_ ? 1 : .55 }
                        // the picture: a program's own, or the glyph of what it is for
                        Item {
                            id: pic
                            readonly property int s: menu.cards ? 36 : grid.side
                            x: menu.cards ? 14 : (parent.width - s) / 2; y: menu.cards ? (parent.height - s) / 2 : 14; width: s; height: s
                            opacity: cell.gone || cell.lacks ? .45 : 1
                            Kirigami.Icon { anchors.fill: parent; visible: !!cell.a.icon; source: cell.a.icon || "" }
                            Glyph { anchors.centerIn: parent; visible: !cell.a.icon; name: cell.a.glyph || "terminal"; width: pic.s * (cell.a.folder ? .78 : .62); height: width; weight: cell.a.folder ? 1.3 : 1.5; color: cell.a.folder ? Skin.line : Skin.text }
                        }
                        Text {
                            visible: !menu.cards
                            anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: grid.side + 21; margins: 9 }
                            text: cell.a.name; color: cell.gone || cell.lacks ? Skin.muted : Skin.text; font.family: Skin.body; font.pixelSize: 13; textFormat: Text.PlainText
                            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: .95
                        }
                        Column {
                            visible: menu.cards
                            anchors { left: pic.right; leftMargin: 12; right: parent.right; rightMargin: cell.lacks || menu.editing || cell.a.folder ? 40 : 12; verticalCenter: parent.verticalCenter }
                            Text { width: parent.width; text: cell.a.name; textFormat: Text.PlainText; elide: Text.ElideRight; color: cell.gone || cell.lacks ? Skin.muted : Skin.text; font.family: Skin.head; font.pixelSize: 15; font.weight: Font.Medium }
                            Text { width: parent.width; visible: text !== ""; text: cell.a.about || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Skin.muted; font.family: Skin.body; font.pixelSize: 12 }
                        }
                        Glyph { visible: cell.lacks && !menu.editing; x: parent.width - 32; y: menu.cards ? (parent.height - 16) / 2 : 12; width: 16; height: 16; name: "download"; color: cell.here ? Skin.line : Skin.muted }
                        Text { visible: !!cell.a.folder; anchors { right: parent.right; top: parent.top; margins: 12 } text: cell.a.n || ""; color: Skin.muted; font.family: Skin.head; font.pixelSize: 13 }
                        Glyph { visible: cell.in_; anchors { right: parent.right; top: parent.top; margins: 12 } width: 16; height: 16; weight: 2.6; name: "tick"; color: Skin.line }
                        // one in each corner, clear of the picture
                        Item {
                            anchors { fill: parent; margins: 6 }
                            visible: menu.editing && !menu.adding && !cell.a.go && !cell.a.folder
                            readonly property bool mine: menu.node.id === "pinned" || menu.node.add.includes(cell.a.id)
                            Mini { name: "pin"; says: "Pin"; visible: !menu.cards && !parent.mine; on: menu.pinned.includes(cell.a.id); onClicked: menu.toggle("pinned", cell.a.id) }
                            Mini { anchors.right: parent.right; name: parent.mine ? "cancel" : "eye"; says: parent.mine ? "Take out" : "Show or hide"; on: !cell.gone; onClicked: parent.mine || cell.a.tool ? menu.put(menu.node.id, cell.a.id) : menu.toggle("hidden", cell.a.id) }
                            Mini { name: "left"; says: "Earlier"; visible: parent.mine && !menu.cards; onClicked: menu.step(cell.a.id, -1) }
                            Mini { y: 28; name: "right"; says: "Later"; visible: parent.mine && !menu.cards; onClicked: menu.step(cell.a.id, 1) }
                        }
                    }
                }
                // ------------------------------------------- choosing a glyph
                GridView {
                    anchors.fill: parent; clip: true
                    visible: menu.drawing
                    model: visible ? Object.keys(Glyphs.PATHS).sort() : []
                    cellWidth: Math.floor((width - 18) / Math.floor((width - 18) / 62)); cellHeight: 58
                    C.ScrollBar.vertical: Bar {}
                    delegate: MouseArea {
                        id: gl
                        required property string modelData
                        readonly property bool on: menu.node.glyph === modelData
                        width: GridView.view.cellWidth; height: 58; hoverEnabled: true
                        onClicked: { menu.draw(menu.node.id, modelData); menu.drawing = false }
                        Accessible.role: Accessible.Button; Accessible.name: modelData
                        Rectangle { anchors { fill: parent; margins: 4 } color: gl.on ? Skin.deep : Skin.surface2; opacity: gl.on || gl.containsMouse ? 1 : .45; border.color: gl.on || gl.containsMouse ? Skin.line : "transparent" }
                        Glyph { anchors.centerIn: parent; width: 26; height: 26; name: gl.modelData }
                    }
                }
                // ----------------------------------------------------- search
                Item {
                    anchors.fill: parent
                    visible: menu.searching
                    Flow {
                        id: hits
                        width: parent.width - 6; spacing: 6; visible: found.count > 0
                        Repeater {
                            id: found
                            model: {
                                const w = search.text.toLowerCase();
                                if (!menu.searching || w.length < 2) return [];
                                const l = Object.keys(menu.tools).filter(k => k.includes(w) || w.length > 3 && menu.tools[k][0].toLowerCase().includes(w)).map(k => menu.tool(k)).filter(a => a && !(a.have && a.icon));
                                return l.sort((a, b) => b.have - a.have || b.tool.startsWith(w) - a.tool.startsWith(w) || a.tool.length - b.tool.length).slice(0, 6);
                            }
                            Chip { required property var modelData; glyph: modelData.have ? "terminal" : "download"; text: modelData.name; onClicked: menu.open(modelData); C.ToolTip.text: modelData.about; C.ToolTip.visible: containsMouse; C.ToolTip.delay: 400 }
                        }
                    }
                    ListView {
                        id: results
                        anchors { fill: parent; topMargin: found.count ? hits.height + 8 : 0 }
                        clip: true; spacing: 2
                        model: menu.searching && menu.runners.count > 0 ? menu.runners.modelForRow(0) : null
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
                }
                Text {
                    anchors.centerIn: parent; width: parent.width * .8; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                    visible: menu.drawing ? false : menu.searching ? (!results.model || results.count === 0) && found.count === 0 : grid.count === 0
                    text: menu.searching || menu.adding ? "Nothing matches \u201C" + search.text + "\u201D."
                        : menu.node.id === "windows" ? "No Windows programs yet.\nDouble-click any .exe to install one."
                        : menu.node.id === "android" ? "No Android apps yet.\nRun sudosoc-android start to set Android up."
                        : menu.node.id === "pinned" ? "Nothing pinned yet.\nRight-click a program and choose Pin."
                        : menu.node.kind === "tools" ? "None of these is installed yet.\nChoose All tools to see what there is."
                        : menu.node.own ? "Nothing in here yet.\nChange this menu, then Put programs in it."
                        : "No applications."
                    color: Skin.muted; font.family: Skin.body; font.pixelSize: 15
                }
            }
        }
    }

    // ------------------------------------------------- which tab it goes to
    Rectangle {
        anchors.fill: parent; visible: menu.giving !== null; color: Qt.alpha(Skin.bg, .8)
        MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: menu.giving = null; onWheel: e => e.accepted = true }
        Plate {
            anchors.centerIn: parent; width: 380; height: Math.min(parent.height - 40, 470); cut: 14; fill: Skin.surface; line: Skin.border
            MouseArea { anchors.fill: parent }
            ColumnLayout {
                anchors { fill: parent; margins: 18 }
                spacing: 10
                Text { Layout.fillWidth: true; elide: Text.ElideRight; textFormat: Text.PlainText; text: menu.giving ? menu.giving.name + " goes into" : ""; color: Skin.text; font.family: Skin.head; font.pixelSize: 17; font.weight: Font.DemiBold }
                ListView {
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    model: menu.giving ? Tree.rows(menu.tree, Object.keys(menu.tree.nodes), [], true).filter(r => !["all", "settings", "linux", "windows", "android"].includes(r.id)) : []
                    C.ScrollBar.vertical: Bar {}
                    delegate: MouseArea {
                        id: to
                        required property var modelData
                        readonly property var n: menu.tree.nodes[modelData.id] || ({ name: "", glyph: "" })
                        readonly property bool in_: menu.giving && menu.has(n, menu.giving.id)
                        width: ListView.view.width - 16; height: 36; hoverEnabled: true
                        onClicked: menu.put(n.id, menu.giving.id)
                        Rectangle { anchors.fill: parent; color: to.in_ ? Skin.deep : Skin.surface2; opacity: to.in_ || to.containsMouse ? 1 : 0 }
                        Glyph { x: 10 + to.modelData.deep * 18; width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter; name: to.n.glyph }
                        Text { x: 38 + to.modelData.deep * 18; anchors.verticalCenter: parent.verticalCenter; text: to.n.name; textFormat: Text.PlainText; color: Skin.text; font.family: Skin.body; font.pixelSize: 14 }
                        Glyph { visible: to.in_; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } width: 16; height: 16; weight: 2.6; name: "tick"; color: Skin.line }
                    }
                }
                RowLayout {
                    Chip { glyph: "plus"; text: "New tab with it"; onClicked: { const a = menu.giving.id; menu.giving = null; menu.editing = true; menu.make(""); menu.put(menu.at, a) } }
                    Item { Layout.fillWidth: true }
                    Chip { glyph: "tick"; text: "Done"; on: true; onClicked: menu.giving = null }
                }
            }
        }
    }
}
