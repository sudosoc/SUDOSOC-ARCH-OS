// SUDOSOC ARCH OS - login screen
//
// Deliberately plain: a wallpaper, the mark, and one field you can start
// typing into. The user is picked from a list only when there is more than
// one account, because on a single-user machine that row is noise.

import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0A0A0A"

    readonly property color cBg:     "#0A0A0A"
    readonly property color cPanel:  "#141414"
    readonly property color cBorder: "#242424"
    readonly property color cMuted:  "#8A8A8A"
    readonly property color cText:   "#E8E6E3"
    readonly property color cAccent: "#2A5894"
    readonly property color cAlert:  "#8B1A26"

    property int selectedUser: 0

    LayoutMirroring.enabled: false
    LayoutMirroring.childrenInherit: true

    Image {
        anchors.fill: parent
        source: config.background || "background.png"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    // Darkens the wallpaper so the panel reads at any brightness.
    Rectangle {
        anchors.fill: parent
        color: "#0A0A0A"
        opacity: 0.55
    }

    // ---------------------------------------------------------------- panel

    Rectangle {
        id: panel
        anchors.centerIn: parent
        width: 420
        height: contentColumn.implicitHeight + 64
        radius: 14
        color: Qt.rgba(0.078, 0.078, 0.078, 0.92)
        border.color: root.cBorder
        border.width: 1

        ColumnLayout {
            id: contentColumn
            anchors.centerIn: parent
            width: parent.width - 64
            spacing: 18

            Image {
                Layout.alignment: Qt.AlignHCenter
                source: "logo.png"
                sourceSize.width: 96
                sourceSize.height: 96
                asynchronous: true
            }

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "SUDOSOC ARCH OS"
                color: root.cText
                font.pixelSize: 15
                font.letterSpacing: 3
                font.bold: true
            }

            Text {
                Layout.alignment: Qt.AlignHCenter
                Layout.bottomMargin: 6
                text: "Linux, Windows and Android on one system"
                color: root.cMuted
                font.pixelSize: 11
            }

            // One account: show the name. Several: let them be chosen.
            Text {
                Layout.fillWidth: true
                visible: userModel.count <= 1
                horizontalAlignment: Text.AlignHCenter
                text: userModel.count === 1
                      ? userModel.data(userModel.index(0, 0), Qt.UserRole + 1) || ""
                      : ""
                color: root.cMuted
                font.pixelSize: 12
            }

            ComboBox {
                id: userBox
                Layout.fillWidth: true
                visible: userModel.count > 1
                model: userModel
                textRole: "name"
                currentIndex: userModel.lastIndex
                onCurrentIndexChanged: root.selectedUser = currentIndex

                contentItem: Text {
                    leftPadding: 12
                    text: userBox.displayText
                    color: root.cText
                    font.pixelSize: 13
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    implicitHeight: 38
                    color: root.cBg
                    border.color: userBox.activeFocus ? root.cAccent : root.cBorder
                    border.width: 1
                    radius: 6
                }
            }

            TextField {
                id: passwordField
                Layout.fillWidth: true
                echoMode: TextInput.Password
                placeholderText: "Password"
                placeholderTextColor: root.cMuted
                color: root.cText
                font.pixelSize: 14
                leftPadding: 12
                focus: true

                background: Rectangle {
                    implicitHeight: 40
                    color: root.cBg
                    border.color: passwordField.activeFocus ? root.cAccent : root.cBorder
                    border.width: 1
                    radius: 6
                }

                onAccepted: root.attemptLogin()
                Keys.onEscapePressed: passwordField.text = ""
            }

            Button {
                id: loginButton
                Layout.fillWidth: true
                text: "Sign in"
                enabled: !root.busy

                contentItem: Text {
                    text: loginButton.text
                    color: loginButton.enabled ? root.cText : root.cMuted
                    font.pixelSize: 13
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    implicitHeight: 40
                    radius: 6
                    color: loginButton.down ? Qt.darker(root.cAccent, 1.3)
                         : loginButton.hovered ? Qt.lighter(root.cAccent, 1.15)
                         : root.cAccent
                }
                onClicked: root.attemptLogin()
            }

            // Only takes up space once there is something to say.
            Text {
                id: message
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: ""
                color: root.cAlert
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                visible: text !== ""
            }
        }
    }

    property bool busy: false

    function attemptLogin() {
        if (root.busy) return
        root.busy = true
        message.text = ""
        var index = userModel.count > 1 ? userBox.currentIndex : 0
        var name = userModel.data(userModel.index(index, 0), Qt.UserRole + 1)
        sddm.login(name, passwordField.text, sessionBox.currentIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            message.text = "That did not work. Try again."
            passwordField.text = ""
            passwordField.forceActiveFocus()
        }
        function onLoginSucceeded() {
            root.busy = false
        }
    }

    // ------------------------------------------------------------- bottom bar

    RowLayout {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        spacing: 16

        ComboBox {
            id: sessionBox
            Layout.preferredWidth: 220
            model: sessionModel
            textRole: "name"
            currentIndex: sessionModel.lastIndex

            contentItem: Text {
                leftPadding: 10
                text: sessionBox.displayText
                color: root.cMuted
                font.pixelSize: 12
                verticalAlignment: Text.AlignVCenter
            }
            background: Rectangle {
                implicitHeight: 32
                color: "transparent"
                border.color: root.cBorder
                border.width: 1
                radius: 6
            }
        }

        Item { Layout.fillWidth: true }

        Text {
            id: clock
            color: root.cMuted
            font.pixelSize: 12
            text: Qt.formatDateTime(new Date(), "dddd d MMMM  ·  HH:mm")
            Timer {
                interval: 1000; running: true; repeat: true
                onTriggered: clock.text =
                    Qt.formatDateTime(new Date(), "dddd d MMMM  ·  HH:mm")
            }
        }

        Item { Layout.fillWidth: true }

        // Named rather than reached through parent: inside contentItem the
        // parent is the button's own content container, which has no text
        // property, so parent.text would leave these blank.
        Button {
            id: rebootButton
            text: "Restart"
            visible: sddm.canReboot
            flat: true
            contentItem: Text {
                text: rebootButton.text
                color: rebootButton.hovered ? root.cText : root.cMuted
                font.pixelSize: 12
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
            background: Item {}
            onClicked: sddm.reboot()
        }

        Button {
            id: powerButton
            text: "Shut down"
            visible: sddm.canPowerOff
            flat: true
            contentItem: Text {
                text: powerButton.text
                color: powerButton.hovered ? root.cAlert : root.cMuted
                font.pixelSize: 12
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
            background: Item {}
            onClicked: sddm.powerOff()
        }
    }

    Component.onCompleted: passwordField.forceActiveFocus()
}
