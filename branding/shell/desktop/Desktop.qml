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
        hunt.tries = 0; hunt.restart();
    }

    // The box for choosing icons is made inside Plasma's folder view, in the
    // colour of whatever style is set. Ours is laid over it. If Plasma ever
    // calls it something else, nothing is found and its own box stays.
    property Item view: null
    function look(i, deep) {
        if (!i || deep > 12) return null;
        if (i.rubberBand !== undefined && i.hoveredItem !== undefined) return i;
        for (const c of i.children) { const f = look(c, deep + 1); if (f) return f }
        return null;
    }
    Timer {
        id: hunt
        property int tries: 0
        interval: 1500
        onTriggered: { desk.view = desk.look(desk.containment, 0); if (!desk.view && ++tries < 8) restart() }
    }
    Component { id: band; Band {} }
    Connections {
        target: desk.view
        ignoreUnknownSignals: true
        property Item mine: null
        function onRubberBandChanged() {
            if (mine) { mine.destroy(); mine = null }
            if (desk.view.rubberBand) mine = band.createObject(null, { box: desk.view.rubberBand });
        }
    }
}
