import QtQuick
import QtQuick.Controls.Basic as C
import "skin.js" as Skin

// The one slider.
C.Slider {
    id: sl
    implicitHeight: 34
    background: Rectangle {
        x: sl.leftPadding; y: sl.height / 2 - 3; width: sl.availableWidth; height: 6; radius: 3; color: Skin.near
        Rectangle { width: Math.max(6, sl.visualPosition * parent.width); height: 6; radius: 3; color: Skin.accent }
    }
    handle: Rectangle {
        x: sl.leftPadding + sl.visualPosition * (sl.availableWidth - width); y: sl.height / 2 - 9
        width: 18; height: 18; radius: 9; color: "#F4F1EA"; border.color: sl.activeFocus || sl.hovered ? Skin.line : Skin.accent
        scale: sl.pressed ? 1.14 : 1
        Behavior on scale { NumberAnimation { duration: Skin.quick } }
    }
}
