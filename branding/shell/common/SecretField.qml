import QtQuick
import QtQuick.Controls.Basic
import "skin.js" as Skin

// Password box and its arrow, one piece.
FocusScope {
    id: f
    property alias text: input.text
    property alias input: input
    property bool busy: false
    property string placeholder: "Password"
    signal accepted()
    implicitHeight: 48; implicitWidth: 340
    function shake() { wobble.restart() }

    Plate {
        id: plate
        width: parent.width; height: parent.height
        cut: 10
        fill: Qt.alpha(Skin.surface, .95)
        line: input.activeFocus ? Skin.line : Skin.border
    }
    TextField {
        id: input
        anchors { left: parent.left; right: go.left; top: parent.top; bottom: parent.bottom; leftMargin: 18; rightMargin: 4 }
        focus: true
        enabled: !f.busy
        echoMode: TextInput.Password
        passwordCharacter: "\u25C6"
        inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
        placeholderText: f.placeholder
        placeholderTextColor: Skin.muted
        color: Skin.text
        selectionColor: Skin.deep
        font.family: Skin.body; font.pixelSize: 16
        background: null
        onAccepted: f.accepted()
    }
    SlantButton {
        id: go
        anchors { right: parent.right; verticalCenter: parent.verticalCenter; rightMargin: 9 }
        width: 52; height: 32
        glyph: "next"; label: "Sign in"; primary: true
        enabled: !f.busy; opacity: f.busy ? .5 : 1
        onClicked: f.accepted()
    }
    SequentialAnimation {
        id: wobble
        loops: 2
        NumberAnimation { target: f; property: "anchors.horizontalCenterOffset"; to: 9; duration: 45 }
        NumberAnimation { target: f; property: "anchors.horizontalCenterOffset"; to: -9; duration: 90 }
        NumberAnimation { target: f; property: "anchors.horizontalCenterOffset"; to: 0; duration: 45 }
    }
}
