import QtQuick
import QtCore
import "skin.js" as Skin
import "first.js" as First

// The login screen. The same scene as the lock screen, because to the person at the keyboard they are one door.
Item {
    id: root
    width: 1920; height: 1080
    LayoutMirroring.enabled: false

    readonly property var secret: scene.secret
    property string typed: ""
    property string message: ""
    property date now: new Date()
    property int sessionIndex: sessionModel.lastIndex
    property int userIndex: Math.max(0, userModel.lastIndex)
    readonly property bool typeName: userModel.count === 0
    property string login: ""
    property string shown: ""
    property string face: ""

    function submit() {
        const who = typeName ? typed : login;
        if (!who) { message = "Enter a user name."; return }
        message = ""; secret.busy = true; sort = /^[0-9]+$/.test(secret.text) ? "numbers" : "letters";
        sddm.login(who, secret.text, sessionIndex);
    }
    // Which keyboard each one is offered: a pad, for a password of figures
    // alone. Learnt when they get in, and nothing else of it is kept.
    property string sort
    readonly property var sorts: { try { return JSON.parse(kept.sorts) } catch (e) { return ({}) } }
    Settings { id: kept; location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/sudosoc-keyboard.ini"; property string sorts: "{}" }
    Timer { interval: 1000; repeat: true; running: true; onTriggered: root.now = new Date() }
    Connections {
        target: sddm
        function onLoginFailed() { secret.busy = false; secret.text = ""; secret.shake(); root.message = "That password is not right."; secret.input.forceActiveFocus() }
        function onLoginSucceeded() { secret.busy = true; root.message = ""; const n = root.typeName ? root.typed : root.login; if (root.sorts[n] !== root.sort) { const a = root.sorts; a[n] = root.sort; kept.sorts = JSON.stringify(a); kept.sync() } }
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
            function take() { if (on) { root.login = name; root.shown = realName || name; root.face = photo } }
            readonly property string photo: icon.endsWith("/faces/.face.icon") ? "" : icon
            onOnChanged: take()
            Component.onCompleted: { take(); root.everyone = root.everyone.concat([{ name: realName || name, face: photo }]) }
        }
    }

    property var everyone: []
    property var sessions: []
    Repeater { model: sessionModel; Item { required property string name; Component.onCompleted: root.sessions = root.sessions.concat([name]) } }

    Rectangle { anchors.fill: parent; color: Skin.bg }
    Image { id: picture; anchors.fill: parent; source: config.background || "background.jpg"; fillMode: Image.PreserveAspectCrop; asynchronous: true }

    // It is simply there. It used to slide in, and when the screen was resized
    // after loading the binding came back and took the password box off the
    // screen with it. Nothing you need in order to log in may depend on an
    // animation, so on this screen nothing moves.
    Door {
        id: door
        moves: false
        name: root.typeName ? "Welcome" : root.shown
        login: root.login; face: root.face; host: sddm.hostName || "sudosoc"
        says: "Linux, Windows and Android on one system"
        note: [keyboard.capsLock ? "Caps Lock is on." : "", root.message].filter(s => s).join("  ")
        bad: root.message !== ""
        typeName: root.typeName; people: root.everyone; who: root.userIndex
        kind: scene.typing.pad && scene.typing.pad !== "auto" ? scene.typing.pad : root.sorts[root.login] || "letters"
        session: root.sessions.length > 1 ? root.sessions[root.sessionIndex] || "" : ""
        onTyped: n => root.typed = n
        onNextSession: root.sessionIndex = (root.sessionIndex + 1) % root.sessions.length
        onChoose: i => { root.userIndex = i; root.secret.text = ""; root.message = ""; root.secret.input.forceActiveFocus() }
        buttons: [["power", "Shut down", sddm.canPowerOff], ["restart", "Restart", sddm.canReboot], ["sleep", "Sleep", sddm.canSuspend], ["switch", "Next user", userModel.count > 1], ["keyboard", "On-screen keyboard", true]].filter(b => b[2])
        onSubmit: root.submit()
        onPress: what => {
            if (what === "power") sddm.powerOff();
            else if (what === "restart") sddm.reboot();
            else if (what === "sleep") sddm.suspend();
            else if (what === "keyboard") { scene.keyboard = !scene.keyboard; root.secret.input.forceActiveFocus() }
            else if (what === "switch") door.choose((root.userIndex + 1) % userModel.count)
        }
    }
    // Settings writes this file when the login screen is to look like the lock.
    Loader { id: mine; source: "Look.qml" }
    readonly property var look: { try { const l = JSON.parse(mine.item.json); if (l.frost !== undefined) return l } catch (e) { } return First.LOOK }   // one from before 0.13 has no glass in it
    Scene { id: scene; anchors.fill: parent; look: root.look; door: door; under: picture; now: root.now; facts: ({ host: door.host, mode: "locked" }) }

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
