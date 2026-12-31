import QtQuick

// What a card needs to know. The lock screen and the login screen each fill
// one in, and answer its two signals.
QtObject {
    property string name
    property string login
    property string says
    property string face
    property string host: "sudosoc"
    property string note
    property bool bad: false
    property bool free: false                // no password is asked for
    property bool moves: true                // may slide and fade
    property var buttons: []                 // [glyph, label]
    property Component above: null
    property Component below: null
    signal submit()
    signal touched()
    signal press(string what)
}
