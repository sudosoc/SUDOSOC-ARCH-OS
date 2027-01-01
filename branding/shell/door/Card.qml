import QtQuick
import "skin.js" as Skin

// What every way in has. A card draws itself on a screen that is always 1080
// lines high, and says where the keyboard goes; the scene does the rest.
Item {
    id: card
    required property var door
    property var mist
    property var facts: ({})
    property date now: new Date()
    property bool open: true
    property bool pad: false                 // the keyboard is a pad of figures
    property real keysW: 0                   // how large it is, 0 when there is none
    property real keysH: 0
    property real keysX: width / 2           // where its middle goes
    property real keysY: height - keysH - 44
    property var secret: null
    readonly property var loc: Qt.locale("en_US")
    readonly property string time: Qt.formatTime(now, "hh:mm")
    readonly property string day: loc.toString(now, "dddd, d MMMM")
    // for a card that has its own answer to what is typed
    signal beat(string what)
    readonly property int slow: door.moves ? 360 : 0

    component Head: Text { color: Skin.text; font.family: Skin.head; font.weight: Font.DemiBold; textFormat: Text.PlainText; elide: Text.ElideRight; style: Text.Raised; styleColor: "#40000000" }
    component Body: Text { color: Skin.muted; font.family: Skin.body; font.pixelSize: 16; textFormat: Text.PlainText; elide: Text.ElideRight; style: Text.Raised; styleColor: "#40000000" }
    // Locked or Lab, as the lamp on the bar says it.
    component Safe: Row {
        id: safe
        required property var card
        readonly property bool lab: safe.card.facts.mode === "lab"
        spacing: 12
        Glyph { width: 28; height: 28; name: "shield"; color: safe.lab ? Skin.warning : Skin.success; hot: color; anchors.verticalCenter: parent.verticalCenter }
        Body { text: safe.lab ? "Lab mode" : "System secure"; color: safe.lab ? Skin.warning : Skin.success; anchors.verticalCenter: parent.verticalCenter }
    }
    component Lockup: Column {
        id: lk
        property real side: 210
        spacing: side * .06
        Item {
            width: lk.side; height: lk.side * .86; anchors.horizontalCenter: parent.horizontalCenter
            Halo { width: parent.width * .8; height: width; anchors.centerIn: parent; color: Skin.line; thickness: 2 }
            Image { anchors.centerIn: parent; source: "images/mark.svg"; sourceSize: Qt.size(lk.side, lk.side); width: lk.side * .92; height: width }
        }
        Image { anchors.horizontalCenter: parent.horizontalCenter; source: "images/wordmark.svg"; sourceSize.width: lk.side; width: lk.side; fillMode: Image.PreserveAspectFit }
        Head { anchors.horizontalCenter: parent.horizontalCenter; text: "ARCH OS"; font.pixelSize: lk.side * .09; font.letterSpacing: lk.side * .035; font.weight: Font.Medium; color: Skin.muted }
    }
    // Who may sign in: a face, or a name to type where nobody is known.
    component Name: Item {
        id: nm
        required property var card
        property real size: 26
        property bool centred: true
        property color ink: Skin.text
        implicitHeight: nm.card.door.typeName ? 58 : hd.implicitHeight; implicitWidth: 380
        Head { id: hd; visible: !nm.card.door.typeName; width: parent.width; text: nm.card.door.name; color: nm.ink; font.pixelSize: nm.size; horizontalAlignment: nm.centred ? Text.AlignHCenter : Text.AlignLeft }
        Loader {
            active: nm.card.door.typeName; anchors.fill: parent
            sourceComponent: Item {
                Glass { anchors.fill: parent; mist: nm.card.mist; radius: 18; press: who.activeFocus ? .3 : 0 }
                Glyph { x: 20; anchors.verticalCenter: parent.verticalCenter; width: 22; height: 22; name: "user" }
                Body { visible: !who.text; x: 58; anchors.verticalCenter: parent.verticalCenter; text: "User name" }
                TextInput {
                    id: who
                    anchors { fill: parent; leftMargin: 58; rightMargin: 16 } verticalAlignment: TextInput.AlignVCenter; clip: true
                    color: Skin.text; font.family: Skin.body; font.pixelSize: 20; focus: true
                    onTextChanged: nm.card.door.typed(text)
                    onAccepted: if (nm.card.secret) nm.card.secret.input.forceActiveFocus()
                    Component.onCompleted: forceActiveFocus()
                }
            }
        }
    }
    component Session: Round {
        id: se
        required property var card
        visible: card.door.session !== ""; mist: card.mist; glyph: "session"; words: card.door.session; side: 40; onClicked: card.door.nextSession()
    }
}
