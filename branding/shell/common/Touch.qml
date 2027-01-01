import QtQuick
import "skin.js" as Skin

// What lies under a piece of the bar when it is pointed at. While it is open
// Plasma marks it, in the same way for every piece there is (gen_plasma, tabbar).
Rectangle {
    property bool open: false
    property bool near: false
    anchors.fill: parent
    radius: Skin.rb; antialiasing: true
    color: Skin.near
    opacity: near && !open ? .85 : 0
    Behavior on opacity { NumberAnimation { duration: Skin.quick } }
}
