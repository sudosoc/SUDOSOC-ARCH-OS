import QtQuick

// What a card needs to know. The lock screen and the login screen each fill
// one in, and answer its signals.
QtObject {
    property string name
    property string login
    property string says
    property string face
    property string host: "sudosoc"
    property string note
    property string session                  // the desktop that will start, if one can choose
    property bool bad: false
    property bool free: false                // no password is asked for
    property bool moves: true                // may slide and fade
    property bool typeName: false            // nobody to choose from: the name is typed
    property var buttons: []                 // [glyph, label]
    property var people: []                  // [{name, face}], when there is more than one
    property int who: 0
    property string beads: "drop"            // how a letter appears: see Bead.qml
    property string kind: "letters"          // or numbers: what the password is made of
    signal submit()
    signal touched()
    signal press(string what)
    signal choose(int i)
    signal typed(string name)
    signal nextSession()
    signal beat(string what)                 // more less none wrong right
}
