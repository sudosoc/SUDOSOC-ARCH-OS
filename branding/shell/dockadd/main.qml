import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as Extras
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin

// The end of the dock: what can be put on it, and how it behaves. Dropping a
// program, a folder, a file or a link here adds it too.
PlasmoidItem {
    id: root
    Plasmoid.icon: "list-add"
    preferredRepresentation: fullRepresentation
    toolTipMainText: "Change the dock"
    toolTipSubText: "Add programs, folders and actions, or drop them here"

    P5.DataSource {
        id: sh
        engine: "executable"
        onNewData: source => disconnectSource(source)
        function run(cmd) { connectSource(cmd + " # " + Date.now()) }
        function quote(s) { return "'" + String(s).replace(/'/g, "'\\''") + "'" }
    }

    // A widget that asks for attention brings a hidden panel out; one that
    // stops asking lets it go again, unless the pointer is on it by then.
    // The strip lies over the last pixels of the dock, so it steps aside while
    // the dock is up: otherwise the pointer rests on it, the dock thinks nobody
    // is there, and leaves.
    function call() { strip.item.visible = false; Plasmoid.status = PlasmaCore.Types.NeedsAttentionStatus; rest.restart() }
    // Three seconds, because a pointer that does not move at all is only
    // noticed by the dock once it does.
    Timer {
        id: rest; interval: 3000
        onTriggered: { Plasmoid.status = PlasmaCore.Types.PassiveStatus; again.restart() }
    }
    Timer { id: again; interval: 700; onTriggered: strip.item.visible = true }
    Loader {
        id: strip
        active: Qt.platform.pluginName.startsWith("wayland") && Plasmoid.location === PlasmaCore.Types.BottomEdge
        source: "Edge.qml"
        onLoaded: {
            const mine = Qt.application.screens.find(s => s.name === root.Screen.name);
            if (mine) item.screen = mine;
            item.wanted = Qt.binding(() => Math.max(480, root.Window.window ? root.Window.window.width : 0));
            item.touched.connect(root.call);
        }
    }

    fullRepresentation: MouseArea {
        id: face
        // Plasma gives a hint only to widgets that fold; this one never does.
        PlasmaCore.ToolTipArea { anchors.fill: parent; mainText: root.toolTipMainText; subText: root.toolTipSubText; location: Plasmoid.location; z: -1 }
        Layout.minimumWidth: 30; Layout.preferredWidth: 30; Layout.maximumWidth: 30
        Layout.fillHeight: true
        hoverEnabled: true
        Accessible.role: Accessible.Button; Accessible.name: "Change the dock"
        onClicked: menu.open(0, 0)

        Plate {
            anchors.centerIn: parent
            width: 24; height: Math.min(parent.height - 14, 40); size: "button"
            readonly property bool hot: face.containsMouse || drop.containsDrag || menu.status === Extras.Menu.Open
            fill: hot ? Skin.near : Skin.surface2; line: hot ? Skin.line : Skin.border
            opacity: hot ? 1 : .6
            Glyph { anchors.centerIn: parent; width: 14; height: 14; weight: 2.6; name: "plus"; color: Skin.text }
        }
        DropArea {
            id: drop
            anchors.fill: parent
            onDropped: e => {
                const l = e.urls && e.urls.length ? e.urls : e.hasText ? [e.text] : [];
                if (l.length) sh.run("sudosoc-dock add " + Array.from(l).map(sh.quote).join(" "));
                e.accept(Qt.CopyAction);
            }
        }
        Extras.Menu {
            id: menu
            visualParent: face
            placement: Extras.Menu.TopPosedLeftAlignedPopup
            Extras.MenuItem { text: "Add a program"; icon: "applications-all"; onClicked: sh.run("sudosoc-dock pick program") }
            Extras.MenuItem { text: "Add a folder or file"; icon: "folder"; onClicked: sh.run("sudosoc-dock pick file") }
            Extras.MenuItem { text: "Add an action"; icon: "system-run"; onClicked: sh.run("sudosoc-dock pick action") }
            Extras.MenuItem { separator: true }
            Extras.MenuItem { text: "Always there"; icon: "window-pin"; onClicked: sh.run("sudosoc-dock hide always") }
            Extras.MenuItem { text: "Step behind windows"; icon: "window-duplicate"; onClicked: sh.run("sudosoc-dock hide behind") }
            Extras.MenuItem { text: "Hide until I touch the edge"; icon: "view-hidden"; onClicked: sh.run("sudosoc-dock hide auto") }
            Extras.MenuItem { separator: true }
            Extras.MenuItem { text: "Arrange, remove, resize"; icon: "preferences-desktop-taskbar"; onClicked: sh.run("sudosoc-settings Dock") }
        }
    }
}
