import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "skin.js" as Skin
import "first.js" as First

// The login screen. Same blade, same field and same clock as the lock
// screen, because to the person at the keyboard they are one door.
Item {
    id: root
    width: 1920; height: 1080
    LayoutMirroring.enabled: false

    readonly property var secret: scene.secret
    property var nameBox: null
    property string message: ""
    property date now: new Date()
    property int sessionIndex: sessionModel.lastIndex
    property int userIndex: Math.max(0, userModel.lastIndex)
    readonly property bool typeName: userModel.count === 0
    property string login: ""
    property string shown: ""
    property string face: ""

    function submit() {
        const who = typeName ? (nameBox ? nameBox.text : "") : login;
        if (!who) { message = "Enter a user name."; return }
        message = ""; secret.busy = true;
        sddm.login(who, secret.text, sessionIndex);
    }
    Timer { interval: 1000; repeat: true; running: true; onTriggered: root.now = new Date() }
    Connections {
        target: sddm
        function onLoginFailed() { secret.busy = false; secret.text = ""; secret.shake(); root.message = "That password is not right."; secret.input.forceActiveFocus() }
        function onLoginSucceeded() { secret.busy = true; root.message = "" }
        function onInformationMessage(m) { root.message = m }
    }
    // The model hands out names by role; delegates are how QML reads one.
    // An account with no photo gets SDDM's stand-in, which is left out.
    Repeater {
        id: users
        model: userModel
        Item {
            required property int index
            required property string name
            required property string realName
            required property string icon
            readonly property bool on: index === root.userIndex
            function take() { if (on) { root.login = name; root.shown = realName || name; root.face = icon.endsWith("/faces/.face.icon") ? "" : icon } }
            onOnChanged: take()
            Component.onCompleted: take()
        }
    }

    Rectangle { anchors.fill: parent; color: Skin.bg }
    Image { anchors.fill: parent; source: config.background || "background.jpg"; fillMode: Image.PreserveAspectCrop; asynchronous: true }

    // It is simply there. It used to slide in, and when the screen was resized
    // after loading the binding came back and took the password box off the
    // screen with it. Nothing you need in order to log in may depend on an
    // animation, so on this screen nothing moves.
    Component {
        id: nameOf
            TextField {
            id: nameField
            Component.onCompleted: { root.nameBox = nameField; forceActiveFocus() }
            height: 46
            placeholderText: "User name"; placeholderTextColor: Skin.muted; color: Skin.text; leftPadding: 18
            font.family: Skin.body; font.pixelSize: 16
            background: Plate { cut: 10; line: nameField.activeFocus ? Skin.line : Skin.border }
            onAccepted: root.secret.input.forceActiveFocus()
        }
    }
    Component {
        id: sessionOf
            ComboBox {
            id: sessions
            height: 38
            visible: count > 1; enabled: visible
            model: sessionModel; textRole: "name"; currentIndex: root.sessionIndex
            onActivated: i => root.sessionIndex = i
            font.family: Skin.body; font.pixelSize: 14
            contentItem: Text { leftPadding: 42; text: sessions.displayText; color: Skin.muted; font: sessions.font; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
            indicator: Glyph { x: 14; y: 9; width: 19; height: 19; name: "session"; color: Skin.muted }
            background: Plate { cut: 8; fill: Qt.alpha(Skin.surface, .8); slash: false; line: sessions.hovered || sessions.activeFocus ? Skin.line : Skin.border }
            delegate: ItemDelegate {
                id: row
                required property int index
                required property string name
                width: sessions.width; height: 36; highlighted: sessions.highlightedIndex === index
                contentItem: Text { text: row.name; color: Skin.text; font: sessions.font; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                background: Rectangle { color: row.highlighted ? Skin.deep : "transparent"; Rectangle { width: 3; height: parent.height; color: Skin.line; visible: row.highlighted } }
            }
            popup: Popup {
                y: sessions.height + 4; width: sessions.width; padding: 6; implicitHeight: list.contentHeight + 12
                contentItem: ListView { id: list; clip: true; model: sessions.popup.visible ? sessions.delegateModel : null; currentIndex: sessions.highlightedIndex }
                background: Plate { cut: 10 }
            }
        }
    }
    Door {
        id: door
        moves: false
        name: root.typeName ? "Welcome" : root.shown
        login: root.login; face: root.face; host: sddm.hostName || "sudosoc"
        says: "Linux, Windows and Android on one system"
        note: [keyboard.capsLock ? "Caps Lock is on." : "", root.message].filter(s => s).join("  ")
        bad: root.message !== ""
        above: root.typeName ? nameOf : null
        below: sessionModel.rowCount() > 1 ? sessionOf : null
        buttons: [["power", "Shut down", sddm.canPowerOff], ["restart", "Restart", sddm.canReboot], ["sleep", "Sleep", sddm.canSuspend], ["switch", "Next user", userModel.count > 1], ["keyboard", "On-screen keyboard", true]].filter(b => b[2])
        onSubmit: root.submit()
        onPress: what => {
            if (what === "power") sddm.powerOff();
            else if (what === "restart") sddm.reboot();
            else if (what === "sleep") sddm.suspend();
            else if (what === "keyboard") { scene.keyboard = !scene.keyboard; root.secret.input.forceActiveFocus() }
            else if (what === "switch") { root.userIndex = (root.userIndex + 1) % userModel.count; root.secret.text = ""; root.secret.input.forceActiveFocus() }
        }
    }
    // Settings writes this file when the login screen is to look like the lock.
    Loader { id: mine; source: "Look.qml" }
    readonly property var look: { try { if (mine.item) return JSON.parse(mine.item.json) } catch (e) { } return First.LOOK }
    Scene { id: scene; anchors.fill: parent; look: root.look; door: door; now: root.now; facts: ({ host: door.host, mode: "locked" }) }

    // The installer reads this line: a theme that loads and shows no
    // password box is as broken as one that does not load.
    Timer {
        interval: 1200; running: true
        onTriggered: {
            const a = secret.mapToItem(root, 0, 0), b = secret.mapToItem(root, secret.width, secret.height);
            const seen = a.x >= 0 && a.y >= 0 && b.x <= root.width && b.y <= root.height;
            console.warn("sudosoc-login: password box " + (seen ? "on screen" : "OFF SCREEN") + " at " + Math.round(a.x) + "," + Math.round(a.y) + " of " + root.width + "x" + root.height);
        }
    }
    onSecretChanged: if (!typeName && secret) secret.input.forceActiveFocus()
}
