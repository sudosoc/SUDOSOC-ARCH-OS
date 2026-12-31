import QtQuick
import QtCore
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator
import org.kde.plasma.private.sessions
import "skin.js" as Skin
import "first.js" as First

// The lock screen. Everything about unlocking is the "authenticator"
// that kscreenlocker provides; this file decides when to ask it and what
// to draw. If it cannot be loaded, kscreenlocker uses its own built-in
// screen, so a mistake here costs looks and not access.
Item {
    id: root
    readonly property var secret: scene.secret || nothing
    QtObject { id: nothing; property string text; property var input: root; function shake() { } }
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
        if (free) { leave(); return }
        const p = secret.text;
        // Emptied now and not when the answer comes: a wrong password takes
        // PAM two seconds, and by then the next try is half typed.
        secret.text = "";
        // Plasma 6.8 asks for a pause after a wrong password; what was
        // typed during it is kept and sent when it ends.
        if (authenticator.pamTimeout === true) { pending = p; return }
        if (checking) { queued = p; return }     // the last answer is still being checked
        checking = true; sort = root.sortOf(p);
        authenticator.respond(p);
    }
    // Which keyboard to offer the next time: a pad for a password of figures
    // alone. That one word is kept, for who has just got in, and nothing else of
    // what was typed.
    property string sort
    function sortOf(p) { return /^[0-9]+$/.test(p) ? "numbers" : "letters" }
    Settings { id: kept; location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/sudosoc/lock/keyboard.ini"; property string sort: "letters" }
    function leave() {
        if (sort && kept.sort !== sort) { kept.sort = sort; kept.sync() }
        sort = ""; door.beat("right"); scene.leaving = true; out.start();
    }
    Timer { id: out; interval: 400; onTriggered: Qt.quit() }
    onOpenChanged: { if (open) { start(); secret.input.forceActiveFocus() } else { secret.text = ""; stop() } }
    onClearPassword: { secret.text = ""; pending = ""; queued = ""; if (open) secret.input.forceActiveFocus() }

    Connections {
        target: authenticator
        ignoreUnknownSignals: true
        function onFailed(kind) {
            if (kind) return;
            root.sort = "";
            root.say("That password is not right.");
            secret.shake();
            if (root.queued.length > 0) root.pending = root.queued;
            root.queued = "";
            root.checking = false;
            secret.input.forceActiveFocus();
            again.restart();
        }
        function onSucceeded() {
            if (authenticator.hadPrompt) { root.leave() } else { root.free = true; root.open = true }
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
        const p = pending; pending = ""; checking = true; sort = sortOf(p);
        authenticator.respond(p);
    }
    Timer { id: again; interval: 3000; onTriggered: { root.start(); if (authenticator.pamTimeout !== true) root.flush() } }
    // If no answer ever comes, do not leave the door jammed.
    Timer { interval: 8000; running: root.checking; onTriggered: { root.checking = false; root.start() } }
    Timer { interval: 1000; repeat: true; running: root.open && !authenticator.unlocked && !root.free; onTriggered: root.start() }
    Timer { interval: 1000; repeat: true; running: true; onTriggered: root.now = new Date() }
    Timer { id: hush; interval: 4000; onTriggered: root.notification = "" }
    Timer { id: idle; interval: 20000; onTriggered: if (secret.text.length === 0 && !root.free && !who.shown) root.open = false; else restart() }

    SessionManagement { id: session }
    Connections { target: session; ignoreUnknownSignals: true; function onAboutToSuspend() { root.clearPassword() } }
    KeyboardIndicator.KeyState { id: caps; key: Qt.Key_CapsLock }

    Door {
        id: door
        name: kscreenlocker_userName
        says: root.free ? "Recognised. Press Enter to continue." : "Locked"
        login: facts.item ? facts.item.facts.user || "" : ""
        host: facts.item ? facts.item.facts.host || "sudosoc" : "sudosoc"
        face: kscreenlocker_userImage !== "" ? "file://" + kscreenlocker_userImage.split("/").map(encodeURIComponent).join("/") : ""
        free: root.free
        kind: scene.typing.pad && scene.typing.pad !== "auto" ? scene.typing.pad : kept.sort
        people: [{ name: name, face: face }].concat(root.others.map(o => ({ name: o.name, face: "" })))
        onChoose: i => { if (i > 0) facts.item.run("switch " + root.others[i - 1].id) }
        note: [caps.locked ? "Caps Lock is on." : "", root.notification].filter(s => s).join("  ")
        bad: root.notification !== ""
        buttons: [["sleep", "Sleep", session.canSuspend], ["hibernate", "Hibernate", session.canHibernate], ["switch", "Switch user", !!facts.item], ["keyboard", "On-screen keyboard", true]].filter(b => b[2])
        onSubmit: root.submit()
        onTouched: root.wake()
        onPress: what => {
            if (what === "sleep") session.suspend();
            else if (what === "hibernate") session.hibernate();
            else if (what === "keyboard") { root.wake(); scene.keyboard = !scene.keyboard; root.secret.input.forceActiveFocus() }
            else if (what === "switch") { root.wake(); who.trouble = ""; root.asked = true; facts.item.run("people") }
        }
    }
    property var others: []                  // who else is signed in
    property bool asked: false
    Loader { id: facts; source: "Facts.qml"; onLoaded: item.run("people") }
    Connections {
        target: facts.item
        ignoreUnknownSignals: true
        function onAnswered(what, out, code) {
            if (what === "people") { try { who.list = JSON.parse(out) } catch (e) { who.list = [] } root.others = who.list; if (root.asked) who.shown = true; root.asked = false }
            else if (what.startsWith("switch")) { if (code) { who.trouble = out.trim() || "The login screen did not answer."; who.shown = true } else who.shown = false }
        }
    }
    // What was chosen in Settings. Without the file, or with one that cannot be
    // read, it is as it came.
    Loader { id: mine; source: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/sudosoc/lock/Look.qml" }
    readonly property var look: { try { const l = JSON.parse(mine.item.json); if (l.frost !== undefined) return l } catch (e) { } return First.LOOK }   // one from before 0.13 has no glass in it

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
    Scene {
        id: scene
        anchors.fill: parent
        look: root.look; door: door; open: root.open; under: typeof wallpaper === "undefined" ? null : wallpaper; now: root.now
        facts: facts.item ? facts.item.facts : ({})
        onAsk: what => { root.wake(); if (facts.item) facts.item.run(what) }
    }
    Asked { id: who; onPick: id => facts.item.run("switch " + id) }

    focus: true
    Keys.onPressed: e => {
        if (e.key === Qt.Key_Escape) { if (who.shown) who.shown = false; else if (scene.keyboard) scene.keyboard = false; else root.open = false; e.accepted = true; return }
        const was = root.open;
        root.wake();
        // The key that wakes the screen is usually the first letter of
        // the password, so it is not thrown away.
        if (!was && e.text.length === 1 && e.text >= " ") secret.text = e.text;
        if (root.free && (e.key === Qt.Key_Return || e.key === Qt.Key_Enter)) root.leave();
        e.accepted = true;
    }
}
