import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "skin.js" as Skin

// The login screen. Same blade, same field and same clock as the lock
// screen, because to the person at the keyboard they are one door.
Item {
    id: root
    width: 1920; height: 1080
    LayoutMirroring.enabled: false

    property string message: ""
    property date now: new Date()
    property int sessionIndex: sessionModel.lastIndex
    property int userIndex: Math.max(0, userModel.lastIndex)
    readonly property bool typeName: userModel.count === 0
    property string login: ""
    property string shown: ""
    property string face: ""

    function submit() {
        const who = typeName ? nameField.text : login;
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

    Column {
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: parent.width * .05; bottomMargin: parent.height * .07 }
        spacing: -6
        Text {
            anchors.right: parent.right; text: Qt.formatTime(root.now, "hh:mm"); color: Skin.text
            font.family: Skin.head; font.weight: Font.DemiBold; font.pixelSize: root.height * .17
        }
        Row {
            anchors.right: parent.right; spacing: 14
            Rectangle { width: 46; height: 3; color: Skin.line; anchors.verticalCenter: parent.verticalCenter; transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.6, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } }
            Text { text: Qt.locale("en_US").toString(root.now, "dddd, d MMMM"); color: Skin.text; font.family: Skin.head; font.pixelSize: root.height * .028 }
        }
    }

    // It is simply there. It used to slide in from x: -width, and when the
    // screen was resized after loading the binding came back and took the
    // password box off the screen with it. Nothing you need in order to
    // log in may depend on an animation.
    Blade {
        id: blade
        width: Math.max(540, parent.width * .37); height: parent.height

        Image { x: 56; y: 50; source: "images/lockup.svg"; sourceSize.height: 34 }
        ColumnLayout {
            anchors { left: parent.left; leftMargin: 56; verticalCenter: parent.verticalCenter }
            width: 350; spacing: 0
            Avatar { Layout.preferredWidth: 116; Layout.preferredHeight: 116; source: root.face }
            RowLayout {
                Layout.topMargin: 24; Layout.fillWidth: true; visible: !root.typeName
                Text { Layout.fillWidth: true; text: root.shown; color: Skin.text; font.family: Skin.head; font.pixelSize: 34; font.weight: Font.DemiBold; elide: Text.ElideRight }
                SlantButton {
                    visible: userModel.count > 1; width: 46; height: 30; glyph: "switch"; label: "Next user"
                    onClicked: { root.userIndex = (root.userIndex + 1) % userModel.count; secret.text = ""; secret.input.forceActiveFocus() }
                }
            }
            TextField {
                id: nameField
                visible: root.typeName; Layout.topMargin: 24; Layout.fillWidth: true; Layout.preferredHeight: 46
                placeholderText: "User name"; placeholderTextColor: Skin.muted; color: Skin.text; leftPadding: 18
                font.family: Skin.body; font.pixelSize: 16
                background: Plate { cut: 10; line: nameField.activeFocus ? Skin.line : Skin.border }
                onAccepted: secret.input.forceActiveFocus()
            }
            Text { Layout.bottomMargin: 24; text: "Linux, Windows and Android on one system"; color: Skin.muted; font.family: Skin.body; font.pixelSize: 15 }
            Item {
                Layout.fillWidth: true; implicitHeight: 48
                SecretField { id: secret; anchors.horizontalCenter: parent.horizontalCenter; width: 350; focus: true; onAccepted: root.submit() }
            }
            Text {
                Layout.topMargin: 14; Layout.fillWidth: true; Layout.preferredHeight: 44; wrapMode: Text.Wrap
                text: [keyboard.capsLock ? "Caps Lock is on." : "", root.message].filter(s => s).join("  ")
                color: root.message ? Skin.error : Skin.warning; font.family: Skin.body; font.pixelSize: 14
            }
            ComboBox {
                id: sessions
                Layout.fillWidth: true; Layout.preferredHeight: 38
                visible: count > 1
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
        Row {
            anchors { left: parent.left; leftMargin: 52; bottom: parent.bottom; bottomMargin: 48 }
            spacing: 4
            SlantButton { glyph: "power"; label: "Shut down"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
            SlantButton { glyph: "restart"; label: "Restart"; visible: sddm.canReboot; onClicked: sddm.reboot() }
            SlantButton { glyph: "sleep"; label: "Sleep"; visible: sddm.canSuspend; onClicked: sddm.suspend() }
        }
    }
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
    Component.onCompleted: (typeName ? nameField : secret.input).forceActiveFocus()
}
