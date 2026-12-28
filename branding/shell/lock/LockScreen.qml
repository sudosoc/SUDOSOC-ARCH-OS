import QtQuick
import QtQuick.Layouts
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator
import org.kde.plasma.private.sessions
import "skin.js" as Skin

// The lock screen. Everything about unlocking is the "authenticator"
// that kscreenlocker provides; this file decides when to ask it and what
// to draw. If it cannot be loaded, kscreenlocker uses its own built-in
// screen, so a mistake here costs looks and not access.
Item {
    id: root
    // looked for by kscreenlocker
    property bool debug: false
    property string notification
    property bool viewVisible: false
    signal clearPassword()
    signal notificationRepeated()
    implicitWidth: 800; implicitHeight: 600

    property bool open: false
    property bool free: false            // unlocked without a password
    property string pending: ""          // sent when the pause ends
    property string queued: ""           // typed while the last one was checked
    property bool checking: false
    property date now: new Date()

    function start() { if (authenticator.graceLocked !== true && authenticator.startAuthenticating) authenticator.startAuthenticating() }
    function stop() { if (authenticator.stopAuthenticating) authenticator.stopAuthenticating() }
    function wake() { if (!open) { open = true } idle.restart() }
    function say(m) { if (m) { notification = m; hush.restart() } }
    function submit() {
        if (free) { Qt.quit(); return }
        const p = secret.text;
        // Emptied now and not when the answer comes: a wrong password takes
        // PAM two seconds, and by then the next try is half typed.
        secret.text = "";
        // Plasma 6.8 asks for a pause after a wrong password; what was
        // typed during it is kept and sent when it ends.
        if (authenticator.pamTimeout === true) { pending = p; return }
        if (checking) { queued = p; return }     // the last answer is still being checked
        checking = true;
        authenticator.respond(p);
    }
    onOpenChanged: { if (open) { start(); secret.input.forceActiveFocus() } else { secret.text = ""; stop() } }
    onClearPassword: { secret.text = ""; pending = ""; queued = ""; if (open) secret.input.forceActiveFocus() }

    Connections {
        target: authenticator
        ignoreUnknownSignals: true
        function onFailed(kind) {
            if (kind) return;
            root.say("That password is not right.");
            secret.shake();
            if (root.queued.length > 0) root.pending = root.queued;
            root.queued = "";
            root.checking = false;
            secret.input.forceActiveFocus();
            again.restart();
        }
        function onSucceeded() {
            if (authenticator.hadPrompt) { Qt.quit() } else { root.free = true; root.open = true }
        }
        function onInfoMessageChanged() { root.say(authenticator.infoMessage) }
        function onErrorMessageChanged() { root.say(authenticator.errorMessage) }
        function onPromptChanged() { root.say(authenticator.prompt) }
        function onPromptForSecretChanged() { secret.input.forceActiveFocus() }
        function onPamTimeoutChanged() {
            if (!authenticator.pamTimeout) root.flush();
        }
    }
    function flush() {
        if (pending.length === 0) return;
        const p = pending; pending = ""; checking = true;
        authenticator.respond(p);
    }
    Timer { id: again; interval: 3000; onTriggered: { root.start(); if (authenticator.pamTimeout !== true) root.flush() } }
    // If no answer ever comes, do not leave the door jammed.
    Timer { interval: 8000; running: root.checking; onTriggered: { root.checking = false; root.start() } }
    Timer { interval: 1000; repeat: true; running: root.open && !authenticator.unlocked && !root.free; onTriggered: root.start() }
    Timer { interval: 1000; repeat: true; running: true; onTriggered: root.now = new Date() }
    Timer { id: hush; interval: 4000; onTriggered: root.notification = "" }
    Timer { id: idle; interval: 12000; onTriggered: if (secret.text.length === 0 && !root.free) root.open = false }

    SessionManagement { id: session }
    Connections { target: session; ignoreUnknownSignals: true; function onAboutToSuspend() { root.clearPassword() } }
    KeyboardIndicator.KeyState { id: caps; key: Qt.Key_CapsLock }

    Rectangle {
        anchors.fill: parent; color: Skin.bg; opacity: root.open ? .45 : .12
        Behavior on opacity { NumberAnimation { duration: 260 } }
    }
    MouseArea {
        property point last: Qt.point(-1, -1)
        anchors.fill: parent; hoverEnabled: true
        cursorShape: root.open ? Qt.ArrowCursor : Qt.BlankCursor
        onPressed: root.wake()
        onPositionChanged: m => {
            if (last.x >= 0 && Math.abs(m.x - last.x) + Math.abs(m.y - last.y) > 4) root.wake();
            last = Qt.point(m.x, m.y);
        }
    }

    // clock
    Column {
        id: clock
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: parent.width * .05; bottomMargin: parent.height * .07 }
        spacing: -6
        Text {
            anchors.right: parent.right
            text: Qt.formatTime(root.now, "hh:mm"); color: Skin.text
            font.family: Skin.head; font.weight: Font.DemiBold; font.pixelSize: root.height * .17
        }
        Row {
            anchors.right: parent.right; spacing: 14
            Rectangle { width: 46; height: 3; color: Skin.line; anchors.verticalCenter: parent.verticalCenter; transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.6, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } }
            Text { text: Qt.locale("en_US").toString(root.now, "dddd, d MMMM"); color: Skin.text; font.family: Skin.head; font.pixelSize: root.height * .028 }
        }
    }

    Blade {
        id: blade
        width: Math.max(540, parent.width * .37); height: parent.height
        x: root.open ? 0 : -width - 60
        visible: x > -width - 50
        Behavior on x { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }

        Image { x: 56; y: 50; source: "images/lockup.svg"; sourceSize.height: 34 }
        ColumnLayout {
            anchors { left: parent.left; leftMargin: 56; verticalCenter: parent.verticalCenter }
            width: 350; spacing: 0
            Avatar { Layout.preferredWidth: 116; Layout.preferredHeight: 116; source: kscreenlocker_userImage !== "" ? "file://" + kscreenlocker_userImage.split("/").map(encodeURIComponent).join("/") : "" }
            Text { Layout.topMargin: 24; text: kscreenlocker_userName; color: Skin.text; font.family: Skin.head; font.pixelSize: 34; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
            Text { Layout.bottomMargin: 24; text: root.free ? "Recognised. Press Enter to continue." : "Locked"; color: Skin.muted; font.family: Skin.body; font.pixelSize: 15 }
            Item {
                Layout.fillWidth: true; implicitHeight: 48
                SecretField {
                    id: secret
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 350; visible: !root.free
                    onAccepted: root.submit()
                    onTextChanged: root.wake()
                }
                SlantButton { visible: root.free; width: 160; height: 46; glyph: "next"; label: "Unlock"; primary: true; onClicked: Qt.quit() }
            }
            Text {
                Layout.topMargin: 14; Layout.fillWidth: true; wrapMode: Text.Wrap; Layout.preferredHeight: 44
                text: [caps.locked ? "Caps Lock is on." : "", root.notification].filter(s => s).join("  ")
                color: root.notification ? Skin.error : Skin.warning
                font.family: Skin.body; font.pixelSize: 14
            }
        }
        Row {
            anchors { left: parent.left; leftMargin: 52; bottom: parent.bottom; bottomMargin: 48 }
            spacing: 4
            SlantButton { glyph: "sleep"; label: "Sleep"; visible: session.canSuspend; onClicked: session.suspend() }
            SlantButton { glyph: "hibernate"; label: "Hibernate"; visible: session.canHibernate; onClicked: session.hibernate() }
            SlantButton { glyph: "switch"; label: "Switch user"; visible: session.canSwitchUser; onClicked: session.switchUser() }
            SlantButton { glyph: "keyboard"; label: "On-screen keyboard"; visible: osk.status === Loader.Ready; onClicked: { secret.input.forceActiveFocus(); osk.item.wanted = !osk.item.wanted; Qt.inputMethod.show() } }
        }
    }

    Loader { id: osk; source: "Osk.qml"; anchors { left: parent.left; right: parent.right; bottom: parent.bottom } }

    focus: true
    Keys.onPressed: e => {
        if (e.key === Qt.Key_Escape) { root.open = false; e.accepted = true; return }
        const was = root.open;
        root.wake();
        // The key that wakes the screen is usually the first letter of
        // the password, so it is not thrown away.
        if (!was && e.text.length === 1 && e.text >= " ") secret.text = e.text;
        if (root.free && (e.key === Qt.Key_Return || e.key === Qt.Key_Enter)) Qt.quit();
        e.accepted = true;
    }
}
