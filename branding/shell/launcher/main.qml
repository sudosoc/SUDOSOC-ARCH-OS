import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.private.sessions as Sessions
import org.kde.kirigami as Kirigami
import org.kde.kitemmodels as Models
import org.kde.coreaddons as KCoreAddons
import "skin.js" as Skin

// One menu for all three systems. Wine and Waydroid both register the
// programs they hold as ordinary .desktop files, so where a program came
// from is readable from its id, and that is what the rail on the left
// sorts by.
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
        property string filter: "all"
        property var counts: ({})
        readonly property bool searching: search.text.length > 0
        readonly property var source: apps.count > 0 ? apps.modelForRow(0) : null

        function launch(model, row) { model.trigger(row, "", null); root.expanded = false }

        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) { search.text = ""; grid.currentIndex = 0; search.forceActiveFocus() }
            }
        }

        Models.KSortFilterProxyModel {
            id: all
            sourceModel: menu.source
            property string want: menu.filter
            onWantChanged: invalidateFilter()
            filterRowCallback: (row, parent) => {
                if (menu.filter === "all") return true;
                const ix = sourceModel.index(row, 0, parent);
                return root.origin(sourceModel.data(ix, favRole)) === menu.filter;
            }
            // Kicker::FavoriteIdRole, found by name so a renumbering in a
            // later Plasma does not quietly break the filter.
            readonly property int favRole: probe.role
        }
        // Reads each row's id once, for the counts beside the filters.
        Instantiator {
            id: probe
            model: menu.source
            property int role: Qt.UserRole + 3
            delegate: QtObject { required property string favoriteId }
            onObjectAdded: recount.restart()
            onObjectRemoved: recount.restart()
        }
        Timer {
            id: recount; interval: 60
            onTriggered: {
                const n = { all: 0, linux: 0, windows: 0, android: 0 };
                for (let i = 0; i < probe.count; ++i) {
                    const o = probe.objectAt(i);
                    if (!o) continue;
                    n.all++; n[root.origin(o.favoriteId)]++;
                }
                // settle which role number carries the id
                if (menu.source && probe.count > 0) {
                    const want = probe.objectAt(0).favoriteId, ix = menu.source.index(0, 0);
                    for (let r = Qt.UserRole; r < Qt.UserRole + 40; ++r)
                        if (menu.source.data(ix, r) === want) { probe.role = r; break }
                    all.invalidateFilter();
                }
                menu.counts = n;
            }
        }

        component Filter: MouseArea {
            id: fl
            property string key
            property string label
            property string icon
            readonly property bool on: menu.filter === key && !menu.searching
            Layout.fillWidth: true; implicitHeight: 44
            hoverEnabled: true
            Accessible.role: Accessible.Button; Accessible.name: label
            onClicked: { search.text = ""; menu.filter = key; search.forceActiveFocus() }
            Rectangle { anchors.fill: parent; color: fl.on ? Skin.deep : Skin.surface2; opacity: fl.on ? 1 : fl.containsMouse ? .9 : 0 }
            Rectangle { width: 3; height: parent.height; color: Skin.line; visible: fl.on }
            Kirigami.Icon { x: 14; width: 26; height: 26; anchors.verticalCenter: parent.verticalCenter; source: fl.icon }
            Text { anchors { left: parent.left; leftMargin: 50; verticalCenter: parent.verticalCenter } text: fl.label; color: fl.on ? "#FFFFFF" : Skin.text; font.family: Skin.head; font.pixelSize: 16; font.weight: fl.on ? Font.DemiBold : Font.Medium }
            Text { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } text: menu.counts[fl.key] ?? 0; color: Skin.muted; font.family: Skin.head; font.pixelSize: 14 }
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
                    Filter { icon: "applications-all"; key: "all"; label: "Everything" }
                    Filter { icon: "utilities-terminal"; key: "linux"; label: "Linux" }
                    Filter { icon: "wine-windows-app"; key: "windows"; label: "Windows" }
                    Filter { icon: "waydroid"; key: "android"; label: "Android" }
                    Item { Layout.fillHeight: true }
                    KCoreAddons.KUser { id: me }
                    Text { Layout.leftMargin: 14; Layout.fillWidth: true; text: me.fullName || me.loginName; elide: Text.ElideRight; color: Skin.text; font.family: Skin.head; font.pixelSize: 15; font.weight: Font.Medium }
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
                    GridView {
                        id: grid
                        anchors.fill: parent; clip: true
                        visible: !menu.searching
                        model: all
                        cellWidth: Math.floor(width / Math.floor(width / 122)); cellHeight: 116
                        boundsBehavior: Flickable.StopAtBounds
                        C.ScrollBar.vertical: C.ScrollBar { contentItem: Rectangle { implicitWidth: 5; color: parent.pressed ? Skin.line : Skin.border } }
                        delegate: MouseArea {
                            id: cell
                            required property int index
                            required property var model
                            width: grid.cellWidth; height: grid.cellHeight
                            hoverEnabled: true
                            onEntered: grid.currentIndex = index
                            Accessible.role: Accessible.Button; Accessible.name: model.display
                            function open() { menu.launch(menu.source, all.mapToSource(all.index(index, 0)).row) }
                            onClicked: open()
                            Plate { anchors.fill: parent; anchors.margins: 4; cut: 10; visible: cell.GridView.isCurrentItem; fill: Skin.deep; line: "transparent" }
                            Kirigami.Icon { anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 16 } width: 48; height: 48; source: cell.model.decoration }
                            Text {
                                anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 70; margins: 9 }
                                text: cell.model.display; color: Skin.text; font.family: Skin.body; font.pixelSize: 13
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: .95
                            }
                        }
                    }
                    ListView {
                        id: results
                        anchors.fill: parent; clip: true; spacing: 2
                        visible: menu.searching
                        model: menu.searching && runners.count > 0 ? runners.modelForRow(0) : null
                        boundsBehavior: Flickable.StopAtBounds
                        delegate: MouseArea {
                            id: hit
                            required property int index
                            required property var model
                            width: results.width - 6; height: 50; hoverEnabled: true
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
                            : "No applications."
                        color: Skin.muted; font.family: Skin.body; font.pixelSize: 15
                    }
                }
            }
        }
    }
}
