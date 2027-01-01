import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.VirtualKeyboard
import QtQuick.VirtualKeyboard.Styles
import org.kde.plasma.keyboard
import "skin.js" as Skin

// One key: a pane with a light edge, as on the lock screen. The key that sends
// is red, and so is a key while it is held.
KeyPanel {
    id: root
    default property alias contentItem: face.contentItem
    property alias background: face.background
    property real padding: BreezeConstants.keyBackgroundMargin
    property real radius: BreezeConstants.buttonRadius
    readonly property bool held: !!control && control.pressed
    readonly property bool sends: !!control && (control.key === Qt.Key_Return || control.key === Qt.Key_Enter)
    property color color: held ? BreezeConstants.normalKeyPressedBackgroundColor : sends ? Qt.alpha(Skin.accent, .8) : control && control.highlighted ? BreezeConstants.highlightedKeyBackgroundColor : BreezeConstants.normalKeyBackgroundColor
    soundEffect: PlasmaKeyboardSettings.soundEnabled ? Qt.resolvedUrl("qrc:///sounds/keyboard_tick2_quiet.wav") : ""
    QQC2.Control {
        id: face
        anchors { fill: parent; margins: root.padding }
        scale: root.held ? .95 : 1
        Behavior on scale { NumberAnimation { duration: Skin.quick; easing.type: Easing.OutCubic } }
        // Glass: what is behind it shows, light falls on its upper edge, and the
        // rim is brighter above than below.
        background: Item {
            Rectangle {
                id: edge
                anchors.fill: parent; radius: root.radius
                readonly property color rim: root.sends || root.held ? Skin.line : Skin.text
                gradient: Gradient { GradientStop { position: 0; color: Qt.alpha(edge.rim, root.held ? 1 : .46) } GradientStop { position: .5; color: Qt.alpha(edge.rim, root.held ? .9 : .12) } GradientStop { position: 1; color: Qt.alpha(edge.rim, root.held ? 1 : .24) } }
            }
            Rectangle { anchors { fill: parent; margins: 1 } radius: root.radius - 1; color: Qt.tint(Skin.bg, root.color) }
            Rectangle { anchors { fill: parent; margins: 1 } radius: root.radius - 1; gradient: Gradient { GradientStop { position: 0; color: Qt.alpha("#FFFFFF", root.held ? .22 : .10) } GradientStop { position: .45; color: "transparent" } } }
        }
    }
    Connections {
        target: root.control
        function onPressedChanged() { if (root.control.pressed && PlasmaKeyboardSettings.vibrationEnabled) Vibration.vibrate(PlasmaKeyboardSettings.vibrationMs) }
    }
}
