import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.coreaddons as KCoreAddons
import org.kde.plasma.private.sessions
import "skin.js" as Skin

// Sleep, restart, shut down, log out. The signals and the context
// properties (sdtype, maysd, canLogout, spdMethods...) are the interface
// ksmserver-logout-greeter looks for; only the drawing is ours.
Item {
    id: root
    // Plasma 6.8 sizes this to the view itself and no longer says how big
    width: typeof screenGeometry !== "undefined" ? screenGeometry.width : 1280
    height: typeof screenGeometry !== "undefined" ? screenGeometry.height : 720

    signal logoutRequested()
    signal haltRequested()
    signal haltUpdateRequested()
    signal suspendRequested(int spdMethod)
    signal rebootRequested()
    signal rebootRequested2(int opt)
    signal rebootUpdateRequested()
    signal cancelRequested()
    signal lockScreenRequested()
    signal cancelSoftwareUpdateRequested()

    readonly property bool updates: typeof softwareUpdatePending !== "undefined" && softwareUpdatePending
    readonly property bool all: sdtype === ShutdownType.ShutdownTypeDefault
    readonly property bool restarting: sdtype === ShutdownType.ShutdownTypeReboot
    readonly property bool halting: sdtype === ShutdownType.ShutdownTypeHalt
    property int timeout: 30
    property int remaining: timeout

    function restart() { updates ? rebootUpdateRequested() : rebootRequested() }
    function halt() { updates ? haltUpdateRequested() : haltRequested() }
    function go() { restarting ? restart() : halting ? halt() : logoutRequested() }

    KCoreAddons.KUser { id: me }
    SessionsModel { id: others; includeUnusedSessions: false; includeOwnSession: false }
    QQC2.Action { shortcut: "Escape"; onTriggered: root.cancelRequested() }
    Timer {
        id: countdown
        running: !root.all; repeat: true; interval: 1000
        onTriggered: { root.remaining--; if (root.remaining <= 0) { stop(); root.go() } }
    }

    Rectangle { anchors.fill: parent; color: Skin.bg; opacity: .90 }
    MouseArea { anchors.fill: parent; onClicked: root.cancelRequested() }

    component Choice: Item {
        id: ch
        property string glyph
        property string title
        property string hint
        signal picked()
        readonly property bool hot: area.containsMouse || activeFocus
        implicitWidth: 190; implicitHeight: 230
        activeFocusOnTab: true
        Keys.onReturnPressed: picked()
        Keys.onEnterPressed: picked()
        Keys.onSpacePressed: picked()
        Accessible.role: Accessible.Button
        Accessible.name: title
        Accessible.onPressAction: picked()
        transform: Translate { y: ch.hot ? -8 : 0; Behavior on y { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } } }
        Plate {
            anchors.fill: parent; cut: 26
            visible: !ch.hot
        }
        // two plates, not one that changes colour: the curve renderer
        // repaints a changed outline but can keep the old fill
        Plate { anchors.fill: parent; cut: 26; visible: ch.hot; fill: Skin.deep; line: Skin.line; lineWidth: 1.6 }
        Glyph {
            anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 46 }
            width: 64; height: 64; name: ch.glyph; weight: 1.3
            color: ch.hot ? Skin.seltext : Skin.text
        }
        Text {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 52 }
            text: ch.title; color: ch.hot ? Skin.seltext : Skin.text
            font.family: Skin.head; font.pixelSize: 19; font.weight: Font.DemiBold
        }
        Text {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 28 }
            text: ch.hint; color: ch.hot ? Skin.text : Skin.muted
            font.family: Skin.body; font.pixelSize: 12
        }
        MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; onClicked: ch.picked(); cursorShape: Qt.PointingHandCursor }
    }

    ColumnLayout {
        anchors.centerIn: parent
        spacing: 0
        Item {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: 150; implicitHeight: 150
            Halo { anchors.fill: parent; thickness: 2.4; progress: root.all ? 1 : root.remaining / root.timeout }
            Image { visible: root.all; anchors.centerIn: parent; anchors.verticalCenterOffset: -4; source: "images/mark.svg"; sourceSize: Qt.size(104, 104) }
            Text {
                visible: !root.all; anchors.centerIn: parent
                text: root.remaining; color: Skin.text
                font.family: Skin.head; font.pixelSize: 58; font.weight: Font.DemiBold
            }
        }
        Text {
            Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 30
            text: root.all ? "Leaving, " + (me.fullName || me.loginName) + "?"
                : root.restarting ? "Restarting" : root.halting ? "Shutting down" : "Logging out"
            color: Skin.text; font.family: Skin.head; font.pixelSize: 34; font.weight: Font.DemiBold
        }
        Text {
            Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6; Layout.bottomMargin: 44
            horizontalAlignment: Text.AlignHCenter
            color: others.count > 0 ? Skin.warning : Skin.muted
            font.family: Skin.body; font.pixelSize: 15
            text: {
                const n = [];
                if (others.count > 0 && !(sdtype === ShutdownType.ShutdownTypeNone))
                    n.push(others.count + " other user" + (others.count > 1 ? "s are" : " is") + " signed in and could lose work.");
                if (typeof rebootToFirmwareSetup !== "undefined" && rebootToFirmwareSetup) n.push("The next restart opens the firmware settings.");
                if (typeof rebootToBootLoaderMenu !== "undefined" && rebootToBootLoaderMenu) n.push("The next restart opens the boot menu.");
                if (typeof rebootToBootLoaderEntry !== "undefined" && rebootToBootLoaderEntry) n.push("The next restart starts " + rebootToBootLoaderEntry + ".");
                if (root.updates) n.push("Downloaded updates will be installed on the way.");
                return n.length ? n.join("\n") : "Save your work first. Press Esc to go back.";
            }
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: 18
            Choice { glyph: "sleep"; title: "Sleep"; hint: "Keep everything open"; visible: root.all && !!spdMethods.SuspendState; onPicked: root.suspendRequested(2) }
            Choice { glyph: "hibernate"; title: "Hibernate"; hint: "Save to disk, power off"; visible: root.all && !!spdMethods.HibernateState; onPicked: root.suspendRequested(4) }
            Choice { glyph: "logout"; title: "Log out"; hint: "End this session"; focus: sdtype === ShutdownType.ShutdownTypeNone; visible: canLogout && (root.all || sdtype === ShutdownType.ShutdownTypeNone); onPicked: root.logoutRequested() }
            Choice { glyph: "restart"; title: "Restart"; hint: root.updates ? "Install updates" : "Start again"; focus: root.restarting; visible: maysd && (root.all || root.restarting); onPicked: root.restart() }
            Choice { glyph: "power"; title: "Shut down"; hint: root.updates ? "Install updates" : "Power off"; focus: root.halting || root.all; visible: maysd && (root.all || root.halting); onPicked: root.halt() }
            Choice { glyph: "cancel"; title: "Cancel"; hint: "Back to work"; onPicked: root.cancelRequested() }
        }
    }
}
