import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.private.sessions as Sessions
import org.kde.plasma.plasma5support as P5
import "skin.js" as Skin

// One menu for all three systems. Wine and Waydroid both register the
// programs they hold as ordinary .desktop files, so where a program came
// from is readable from its id. The security tools come from sudosoc-menu,
// installed or not. Which tabs there are is worked out in tree.js, and all of
// it is the widget's own configuration, changed from the menu itself:
// right-click a program, or the pencil at the bottom left. Menu.qml is what
// one sees.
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
        id: appsModel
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
        id: findModel
        appletInterface: root
        mergeResults: true
        runners: ["krunner_services", "krunner_systemsettings", "krunner_placesrunner", "krunner_recentdocuments",
                  "baloosearch", "calculator", "unitconverter", "krunner_shell", "locations"]
    }
    Sessions.SessionManagement { id: sessionOf }
    P5.DataSource {
        id: shell
        engine: "executable"
        onNewData: source => disconnectSource(source)
        // The number makes every call a new one; the same source twice is
        // otherwise answered from memory.
        function run(cmd) { connectSource(cmd + " # " + Date.now()); root.expanded = false }
    }
    // The tools, and what kind of program each one is. Asked for again when the
    // menu closes, so what was installed meanwhile is there next time.
    property var data_: ({ tabs: [], tools: {}, kinds: {} })
    P5.DataSource {
        id: ask
        engine: "executable"
        onNewData: (source, got) => {
            disconnectSource(source);
            try { root.data_ = JSON.parse(got.stdout) } catch (e) { }
        }
        function look() { connectSource("sudosoc-menu data # " + Date.now()) }
        Component.onCompleted: look()
    }
    onExpandedChanged: if (!root.expanded) ask.look()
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

    fullRepresentation: Menu { host: root; apps: appsModel; runners: findModel; session: sessionOf; sh: shell }
}
