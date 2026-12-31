import QtQuick
import "skin.js" as Skin

// What has to be said: a wrong password, Caps Lock.
Text {
    required property var door
    height: 22; wrapMode: Text.Wrap; textFormat: Text.PlainText; text: door.note
    color: door.bad ? Skin.text : Skin.warning; font.family: Skin.body; font.pixelSize: 15; font.weight: door.bad ? Font.DemiBold : Font.Normal
    style: Text.Raised; styleColor: "#66000000"
}
