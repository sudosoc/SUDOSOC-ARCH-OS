import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.extras as Extras
import org.kde.taskmanager as Tasks
import "skin.js" as Skin

// What is running, on the bar: where a window that was put away is found again.
// A click brings it up or puts it away; the middle button closes it; the wheel
// goes through them; the right button has the rest.
PlasmoidItem {
    id: root
    Plasmoid.icon: "preferences-system-windows"
    preferredRepresentation: fullRepresentation
    readonly property var cfg: Plasmoid.configuration
    readonly property string style: cfg.style
    readonly property bool named: style === "names" || style === "pills"

    Tasks.VirtualDesktopInfo { id: desks }
    Tasks.ActivityInfo { id: acts }
    Tasks.TasksModel {
        id: tasks
        virtualDesktop: desks.currentDesktop
        activity: acts.currentActivity
        screenGeometry: Plasmoid.containment ? Plasmoid.containment.screenGeometry : Qt.rect(0, 0, 0, 0)
        filterByVirtualDesktop: root.cfg.here
        filterByActivity: true
        filterNotMinimized: root.cfg.only === "away"
        sortMode: Tasks.TasksModel.SortAlpha
        groupMode: root.cfg.group ? Tasks.TasksModel.GroupApplications : Tasks.TasksModel.GroupDisabled
        groupInline: false
        launcherList: []
    }

    Extras.Menu {
        id: menu
        property int at: -1
        property var of: null
        placement: Extras.Menu.BottomPosedLeftAlignedPopup
        Extras.MenuItem { text: "New window"; icon: "window-new"; visible: !!menu.of && menu.of.CanLaunchNewInstance === true; onClicked: tasks.requestNewInstance(tasks.makeModelIndex(menu.at)) }
        Extras.MenuItem { text: menu.of && menu.of.IsMinimized ? "Bring it back" : "Put it away"; icon: "window-minimize"; onClicked: tasks.requestToggleMinimized(tasks.makeModelIndex(menu.at)) }
        Extras.MenuItem { text: "Whole screen, or not"; icon: "window-maximize"; visible: !!menu.of && menu.of.IsMaximizable === true; onClicked: tasks.requestToggleMaximized(tasks.makeModelIndex(menu.at)) }
        Extras.MenuItem { text: "Keep above others"; icon: "window-keep-above"; checkable: true; checked: !!menu.of && menu.of.IsKeepAbove === true; onClicked: tasks.requestToggleKeepAbove(tasks.makeModelIndex(menu.at)) }
        Extras.MenuItem { separator: true }
        Extras.MenuItem { text: menu.of && menu.of.IsGroupParent ? "Close all of them" : "Close"; icon: "window-close"; onClicked: tasks.requestClose(tasks.makeModelIndex(menu.at)) }
    }

    fullRepresentation: Item {
        id: face
        // As wide as it needs, and no wider than there is room for.
        readonly property int room: Math.max(0, (Plasmoid.containment ? Plasmoid.containment.screenGeometry.width : 1280) * .34)
        readonly property int side: Math.max(16, Math.min(22, height * .6))
        readonly property int each: root.named && tasks.count > 0 ? Math.max(side + 18, Math.min(190, room / tasks.count)) : root.style === "dots" ? 16 : side + 14
        implicitWidth: tasks.count ? row.width + 8 : 0
        Layout.minimumWidth: implicitWidth; Layout.maximumWidth: implicitWidth; Layout.fillHeight: true
        WheelHandler {
            property real sum: 0
            onWheel: e => {
                sum += e.angleDelta.y;
                if (Math.abs(sum) < 110) return;
                const d = sum > 0 ? -1 : 1, n = tasks.count; sum = 0;
                if (!n) return;
                const now = tasks.activeTask.valid ? tasks.activeTask.row : d > 0 ? -1 : 0;
                tasks.requestActivate(tasks.makeModelIndex((now + d + n) % n));
            }
        }
        Row {
            id: row
            x: 4; height: parent.height; spacing: root.style === "pills" ? 5 : 2
            add: Transition { NumberAnimation { properties: "opacity"; from: 0; to: 1; duration: Skin.calm } }
            move: Transition { NumberAnimation { properties: "x"; duration: Skin.calm; easing.type: Easing.OutCubic } }
            Repeater {
                model: tasks
                MouseArea {
                    id: t
                    required property int index
                    required property var model
                    readonly property bool on: model.IsActive === true
                    readonly property bool away: model.IsMinimized === true
                    readonly property bool calls: model.IsDemandingAttention === true
                    readonly property int many: model.IsGroupParent ? model.ChildCount : 1
                    readonly property string says: many > 1 ? model.AppName + ", " + many + " windows" : model.display || model.AppName || ""
                    height: row.height
                    width: root.style === "dots" ? (on ? Math.min(150, tag.implicitWidth + 24) : 14) : root.named ? Math.min(face.each, pic.width + tag.implicitWidth + 28) : face.each
                    Behavior on width { NumberAnimation { duration: Skin.calm; easing.type: Easing.OutCubic } }
                    clip: true
                    hoverEnabled: true
                    acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
                    Accessible.role: Accessible.Button; Accessible.name: says + (away ? ", put away" : on ? ", in front" : "")
                    function at() { return tasks.makeModelIndex(index) }
                    // Where the window flies to when it is put away.
                    function tell() { const p = mapToGlobal(0, 0); tasks.requestPublishDelegateGeometry(at(), Qt.rect(p.x, p.y, width, height), t) }
                    Component.onCompleted: still.restart()     // not later by itself: it may be gone by then
                    onXChanged: still.restart()
                    Timer { id: still; interval: 400; onTriggered: t.tell() }
                    onClicked: e => {
                        if (e.button === Qt.RightButton) { menu.at = index; menu.of = model; menu.visualParent = t; menu.openRelative() }
                        else if (e.button === Qt.MiddleButton) tasks.requestClose(at());
                        else if (many > 1) tasks.requestActivate(tasks.makeModelIndex(index, next++ % many));
                        else if (on) tasks.requestToggleMinimized(at());
                        else tasks.requestActivate(at());
                    }
                    property int next: 0
                    Rectangle {
                        visible: root.style !== "dots"
                        anchors { fill: parent; topMargin: 3; bottomMargin: 3 }
                        radius: Skin.rb; antialiasing: true
                        color: t.calls ? Skin.accent : t.on ? Skin.sel : t.containsMouse ? Skin.near : root.style === "pills" ? Skin.surface2 : "transparent"
                        border { width: root.style === "pills" || t.on ? 1 : 0; color: t.on || t.calls ? Skin.line : Skin.border }
                        opacity: root.style === "pills" && t.away && !t.containsMouse ? .55 : 1
                        Behavior on color { ColorAnimation { duration: Skin.quick } }
                    }
                    Kirigami.Icon {
                        id: pic
                        visible: root.style !== "dots"
                        x: root.named ? 8 : (t.width - width) / 2; y: (t.height - height) / 2 - (root.named ? 0 : 1)
                        width: face.side; height: width; source: t.model.decoration; animated: false
                        opacity: t.away && !t.containsMouse ? .5 : 1
                        Behavior on opacity { NumberAnimation { duration: Skin.quick } }
                    }
                    Text {
                        id: tag
                        visible: root.named || root.style === "dots" && t.on
                        anchors { verticalCenter: parent.verticalCenter; left: root.style === "dots" ? parent.left : pic.right; leftMargin: root.style === "dots" ? 12 : 7; right: parent.right; rightMargin: 9 }
                        text: t.many > 1 ? t.model.AppName + "  " + t.many : t.model.AppName && root.style === "dots" ? t.model.AppName : t.model.display || ""
                        color: t.on ? Skin.seltext : t.away ? Skin.muted : Skin.text
                        font.family: Skin.body; font.pixelSize: Skin.small; elide: Text.ElideRight; textFormat: Text.PlainText
                    }
                    // Under an icon: a stroke for the one in front, a dot for each that runs.
                    Row {
                        visible: root.style === "icons"
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 2 } spacing: 2
                        Repeater { model: t.on ? 1 : Math.min(3, t.many); Rectangle { width: t.on ? 14 : 3; height: 3; radius: 1.5; color: t.on || t.calls ? Skin.line : t.away ? Skin.muted : Skin.text; Behavior on width { NumberAnimation { duration: Skin.quick } } } }
                    }
                    Rectangle {
                        visible: root.style === "dots"
                        anchors.verticalCenter: parent.verticalCenter; x: 3
                        width: t.on ? 4 : 8; height: t.on ? 16 : 8; radius: t.on ? 2 : 4
                        color: t.on || t.calls ? Skin.line : t.away ? "transparent" : t.containsMouse ? Skin.text : Skin.muted
                        border { width: t.away ? 1.5 : 0; color: Skin.muted }
                    }
                    Hint { text: t.says + (t.away ? "\nPut away" : ""); visible: t.containsMouse && !(root.style === "dots" && t.on) }
                }
            }
        }
    }
}
