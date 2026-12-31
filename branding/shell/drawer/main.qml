import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin

// The button on the dock that stretches it into every program there is. The
// sheet itself is a window of its own over the whole screen, so that it can
// grow out of the dock: Sheet.qml, in Over.qml on Wayland and Above.qml on X11.
PlasmoidItem {
    id: root
    Plasmoid.icon: "applications-all"
    preferredRepresentation: fullRepresentation
    toolTipMainText: "Programs"
    toolTipSubText: "Everything on this machine, in folders"
    readonly property var cfg: Plasmoid.configuration
    readonly property bool wayland: Qt.platform.pluginName.startsWith("wayland")
    property var data_: ({ tabs: [], tools: {}, kinds: {} })
    property var programs: []                   // {row, name, icon, id, from}
    readonly property bool up: hold.item ? hold.item.up : false

    function origin(id) {
        const s = (id || "").toLowerCase();
        return s.includes("waydroid") ? "android" : s.includes("wine") || s.includes("bottles") || s.includes("proton") ? "windows" : "linux";
    }
    function launch(row) { appsModel.modelForRow(0).trigger(row, "", null) }
    function toggle() {
        if (hold.item && hold.item.up) { hold.item.shut(); return }
        hold.active = true;
        const w = root.Window.window, s = Qt.application.screens.find(x => x.name === root.Screen.name);
        if (s) hold.item.screen = s;
        hold.item.from = Qt.size(w ? w.width : 500, w ? w.height : 70);
        hold.item.show_();
    }
    Plasmoid.onActivated: toggle()

    Kicker.RootModel {
        id: appsModel
        autoPopulate: false; appletInterface: root; appNameFormat: 0
        flat: true; sorted: true; showSeparators: false; showTopLevelItems: false
        showAllApps: true; showAllAppsCategorized: false
        showRecentApps: false; showRecentDocs: false; showPowerSession: false; showFavoritesPlaceholder: false
        Component.onCompleted: refresh()
    }
    Instantiator {
        id: probe
        model: appsModel.count > 0 ? appsModel.modelForRow(0) : null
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
        id: gather; interval: 80
        onTriggered: {
            const l = [];
            for (let i = 0; i < probe.count; ++i) {
                const o = probe.objectAt(i);
                if (o) l.push({ row: o.index, name: o.display, icon: o.decoration, id: o.favoriteId, from: root.origin(o.favoriteId) });
            }
            root.programs = l;
            ask.look();                         // a new program has a kind too
        }
    }
    P5.DataSource {
        id: ask
        engine: "executable"
        onNewData: (source, got) => {
            disconnectSource(source);
            try { root.data_ = JSON.parse(got.stdout) } catch (e) { }
        }
        function look() { connectSource("sudosoc-menu data # " + Date.now()) }
    }
    P5.DataSource {
        id: shell
        engine: "executable"
        onNewData: source => disconnectSource(source)
        function run(cmd) { connectSource(cmd + " # " + Date.now()) }
    }
    Loader {
        id: hold
        active: false
        source: root.wayland ? "Over.qml" : "Above.qml"
        onLoaded: { item.host = root; item.sh = shell }
    }

    fullRepresentation: MouseArea {
        id: face
        // Plasma gives a hint only to widgets that fold; this one never does.
        PlasmaCore.ToolTipArea { anchors.fill: parent; mainText: root.toolTipMainText; subText: root.toolTipSubText; location: Plasmoid.location; z: -1 }
        readonly property int side: Math.min(width, height)
        Layout.minimumWidth: height; Layout.preferredWidth: height; Layout.maximumWidth: height
        Layout.fillHeight: true
        hoverEnabled: true
        Accessible.role: Accessible.Button; Accessible.name: "Programs"
        onClicked: root.toggle()
        Plate {
            anchors.centerIn: parent
            width: Math.round(face.side * .74); height: width; cut: width * .2
            fill: root.up || face.containsMouse ? Skin.deep : Skin.surface2; line: root.up || face.containsMouse ? Skin.line : Skin.border
            Behavior on scale { NumberAnimation { duration: 120 } }
            scale: face.pressed ? .92 : 1
            Grid {
                anchors.centerIn: parent; columns: 3; spacing: Math.max(2, parent.width * .075)
                Repeater {
                    model: 9
                    Rectangle {
                        required property int index
                        width: Math.round(face.side * .115); height: width
                        color: index === 4 ? Skin.line : Skin.text
                        opacity: index === 4 || root.up || face.containsMouse ? 1 : .8
                    }
                }
            }
        }
    }
}
