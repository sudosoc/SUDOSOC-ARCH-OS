import QtQuick
import QtQuick.VirtualKeyboard

// The on-screen keyboard. It has to exist even when nobody wants it: on
// Plasma before 6.8 the greeter loads Qt's keyboard, and Qt opens one of
// its own over half the screen if it finds no panel in the window.
InputPanel {
    property bool wanted: false
    visible: wanted && active
    onActiveChanged: if (!active) wanted = false
}
