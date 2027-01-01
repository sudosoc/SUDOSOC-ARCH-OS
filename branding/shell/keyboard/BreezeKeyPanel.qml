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
    property color color: held ? BreezeConstants.normalKeyPressedBackgroundColor : sends ? Skin.sel : control && control.highlighted ? BreezeConstants.highlightedKeyBackgroundColor : BreezeConstants.normalKeyBackgroundColor
    soundEffect: PlasmaKeyboardSettings.soundEnabled ? Qt.resolvedUrl("qrc:///sounds/keyboard_tick2_quiet.wav") : ""
    QQC2.Control {
        id: face
        anchors { fill: parent; margins: root.padding }
        scale: root.held ? .95 : 1
        Behavior on scale { NumberAnimation { duration: Skin.quick; easing.type: Easing.OutCubic } }
        background: Rectangle { color: root.color; radius: root.radius; border { width: 1; color: root.sends || root.held ? Skin.line : Skin.rim } }
    }
    Connections {
        target: root.control
        function onPressedChanged() { if (root.control.pressed && PlasmaKeyboardSettings.vibrationEnabled) Vibration.vibrate(PlasmaKeyboardSettings.vibrationMs) }
    }
}
