// Plasma's own desktop view, plus our entries in its right-click menu.
// Everything else stays upstream's file, so it follows Plasma's updates.
import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5
import "file:///usr/share/plasma/shells/org.kde.plasma.desktop/contents/views" as Plasma

Plasma.Desktop {
    id: desk

    P5.DataSource {
        id: sh
        engine: "executable"
        onNewData: source => disconnectSource(source)
    }
    property list<QtObject> mine: [
        PlasmaCore.Action { text: "Change Wallpaper"; icon.name: "preferences-desktop-wallpaper"; onTriggered: sh.connectSource("sudosoc-settings Wallpapers") },
        PlasmaCore.Action { text: "Change Theme"; icon.name: "preferences-desktop-theme"; onTriggered: sh.connectSource("sudosoc-settings Themes") },
        PlasmaCore.Action { text: "Settings"; icon.name: "sudosoc-settings"; onTriggered: sh.connectSource("sudosoc-settings") },
        PlasmaCore.Action { text: "Arsenal"; icon.name: "sudosoc-arsenal"; onTriggered: sh.connectSource("sudosoc-arsenal") },
        PlasmaCore.Action { isSeparator: true }
    ]
    property var given: null
    onContainmentChanged: Qt.callLater(give)
    Component.onCompleted: Qt.callLater(give)
    function give() {
        if (!containment || !containment.plasmoid || given === containment)
            return;
        given = containment;
        for (const a of mine)
            containment.plasmoid.contextualActions.push(a);
    }
}
