import QtQuick
import QtQuick.Controls.Basic
import "skin.js" as Skin

// Password box and its arrow, one piece.
FocusScope {
    id: f
    property alias text: input.text
    property alias input: input
    property bool busy: false
    property bool plain: false               // a line of a console: no box, no arrow
    property string placeholder: "Password"
    property color ink: Skin.text
    property string family: Skin.body
    signal accepted()
    implicitHeight: 48; implicitWidth: 340
    function shake() { wobble.restart() }
    // for the keyboard on the screen
    function put(s) { input.insert(input.cursorPosition, s) }
    function back() { if (input.cursorPosition > 0) input.remove(input.cursorPosition - 1, input.cursorPosition) }

    property real nudge: 0
    transform: Translate { x: f.nudge }
    Plate {
        id: plate
        visible: !f.plain
        width: parent.width; height: parent.height
        cut: 10
        fill: Qt.alpha(Skin.surface, .95)
        line: input.activeFocus ? Skin.line : Skin.border
    }
    TextField {
        id: input
        anchors { left: parent.left; right: f.plain ? parent.right : go.left; top: parent.top; bottom: parent.bottom; leftMargin: f.plain ? 0 : 18; rightMargin: 4 }
        focus: true
        enabled: !f.busy
        leftPadding: 0
        echoMode: TextInput.Password
        passwordCharacter: f.plain ? "*" : "\u25C6"
        inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
        placeholderText: f.plain ? "" : f.placeholder
        placeholderTextColor: Skin.muted
        color: f.ink
        selectionColor: Skin.deep
        font.family: f.family; font.pixelSize: f.plain ? 18 : 16
        background: null
        onAccepted: f.accepted()
    }
    SlantButton {
        id: go
        visible: !f.plain
        anchors { right: parent.right; verticalCenter: parent.verticalCenter; rightMargin: 9 }
        width: 52; height: 32
        glyph: "next"; label: "Sign in"; primary: true
        enabled: !f.busy; opacity: f.busy ? .5 : 1
        onClicked: f.accepted()
    }
    SequentialAnimation {
        id: wobble
        loops: 2
        NumberAnimation { target: f; property: "nudge"; to: 9; duration: 45 }
        NumberAnimation { target: f; property: "nudge"; to: -9; duration: 90 }
        NumberAnimation { target: f; property: "nudge"; to: 0; duration: 45 }
    }
}
