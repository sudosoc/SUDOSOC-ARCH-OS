import QtQuick
import "skin.js" as Skin

// The password, in glass. A dot drops in for each letter. The eye shows what
// was typed for as long as it is held open, and never on its own.
FocusScope {
    id: f
    required property var door
    property var mist
    property alias text: input.text
    property alias input: input
    property bool busy: false
    property bool bare: false                // no box: the card draws one of its own
    property bool centred: false
    property bool lock: true
    property bool eye: true
    property real radius: 18
    property real dot: 10
    property string placeholder: "Password"
    property string family: Skin.body
    property string mark: ""                 // a letter in place of the dots
    property bool open: false                // the eye
    property alias beads: beads_             // one for each letter, so that only the new one drops in
    ListModel { id: beads_ }
    signal accepted()
    implicitHeight: 58; implicitWidth: 380
    onAccepted: door.submit()
    function shake() { open = false; wobble.restart(); door.beat("wrong") }
    // for the keyboard on the screen
    function put(s) { input.insert(input.length, s) }
    function back() { if (input.length > 0) input.remove(input.length - 1, input.length) }

    property real nudge: 0
    transform: Translate { x: f.nudge }
    Glass {
        id: box
        visible: !f.bare; anchors.fill: parent; mist: f.mist; radius: f.radius
        warm: f.door.bad ? .8 : 0; Behavior on warm { NumberAnimation { duration: 200 } }
        press: beat.value
    }
    QtObject { id: beat; property real value: 0 }
    NumberAnimation { id: fall; target: beat; property: "value"; from: .55; to: 0; duration: 420; easing.type: Easing.OutCubic }
    Glyph { visible: f.lock && !f.bare; x: 20; anchors.verticalCenter: parent.verticalCenter; width: 22; height: 22; name: "lock"; color: Skin.text }

    Item {
        id: room
        anchors { fill: parent; leftMargin: f.bare ? 0 : f.lock ? 50 : 16; rightMargin: f.bare ? 0 : side.width + 18 }
        clip: true
        TextInput {
            id: input
            property int was: 0
            anchors.fill: parent; verticalAlignment: TextInput.AlignVCenter; horizontalAlignment: f.centred ? TextInput.AlignHCenter : TextInput.AlignLeft
            focus: true; readOnly: f.busy; clip: true
            echoMode: f.open ? TextInput.Normal : TextInput.Password
            inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
            color: f.open ? Skin.text : "transparent"; selectionColor: "transparent"; selectedTextColor: color; font.family: f.family; font.pixelSize: 19
            cursorDelegate: Item { }
            // What is typed goes to the end, for only dots are seen.
            onCursorPositionChanged: if (cursorPosition !== length) cursorPosition = length
            onLengthChanged: { if (length !== was) { f.door.beat(length > was ? "more" : length ? "less" : was > 1 ? "none" : "less"); if (length > was) fall.restart(); was = length } while (beads_.count < length) beads_.append({ n: 0 }); while (beads_.count > length) beads_.remove(beads_.count - 1); f.door.touched() }
            onAccepted: f.accepted()
            Accessible.name: "Password"
        }
        Row {
            id: dots
            visible: !f.open
            x: { const w = f.width, over = width + 14 - room.width; return over > 0 ? -over : !f.centred ? 8 : (room.width - width) / 2 }
            anchors.verticalCenter: parent.verticalCenter; spacing: f.mark ? 2 : f.dot * .75
            Repeater {
                model: beads_
                Item {
                    width: f.mark ? star.implicitWidth : f.dot; height: f.dot
                    Rectangle { visible: !f.mark; anchors.fill: parent; radius: width / 2; color: Skin.text }
                    Text { id: star; visible: !!f.mark; anchors.centerIn: parent; text: f.mark; color: Skin.text; font.family: f.family; font.pixelSize: 19 }
                    scale: 1
                    NumberAnimation on scale { from: 2.1; to: 1; duration: 230; easing.type: Easing.OutBack; running: f.door.moves }
                }
            }
        }
        Text { visible: input.length === 0 && !!text; anchors { fill: parent; leftMargin: f.centred ? 0 : 16 } verticalAlignment: Text.AlignVCenter; horizontalAlignment: f.centred ? Text.AlignHCenter : Text.AlignLeft; text: f.busy ? "One moment" : f.placeholder; color: Skin.muted; font.family: Skin.body; font.pixelSize: 16 }
        Rectangle {
            visible: input.activeFocus && !f.busy && !(f.centred && input.length === 0)
            x: Math.min(room.width - 3, f.open ? Math.min(input.cursorRectangle.x, room.width - 3) : dots.x + dots.width + (input.length ? 7 : 0)); anchors.verticalCenter: parent.verticalCenter
            width: 2; height: 24; color: Skin.line
            Timer { interval: 530; repeat: true; running: input.activeFocus; onTriggered: parent.opacity = parent.opacity ? 0 : 1; onRunningChanged: parent.opacity = 1 }
        }
    }
    Row {
        id: side
        visible: !f.bare
        anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter } spacing: 6
        MouseArea {
            visible: f.eye; width: 38; height: 38; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Button; Accessible.name: "Show what was typed"
            onClicked: { f.open = !f.open; input.forceActiveFocus() }
            Glyph { anchors.centerIn: parent; width: 22; height: 22; name: f.open ? "eye" : "eye-off"; color: parent.containsMouse || f.open ? Skin.text : Skin.muted }
        }
        Round {
            mist: f.mist; glyph: "next"; label: "Sign in"; warm: true; side: 40; activeFocusOnTab: false
            visible: width > 1; width: input.length ? 40 : 0; opacity: input.length ? 1 : 0; clip: width < 40
            Behavior on width { enabled: f.door.moves; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            onClicked: f.accepted()
        }
    }
    Timer { interval: 6000; running: f.open; onTriggered: f.open = false }
    SequentialAnimation {
        id: wobble
        loops: 2
        NumberAnimation { target: f; property: "nudge"; to: 12; duration: 45 }
        NumberAnimation { target: f; property: "nudge"; to: -12; duration: 90 }
        NumberAnimation { target: f; property: "nudge"; to: 0; duration: 45 }
    }
}
