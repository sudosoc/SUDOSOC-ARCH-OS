import QtQuick
import QtQuick.Effects
import "skin.js" as Skin

Item {
    id: a
    property string source
    implicitWidth: 112; implicitHeight: 112
    Rectangle { anchors.fill: parent; anchors.margins: 9; radius: width / 2; color: Skin.surface }
    Glyph {
        anchors.centerIn: parent; width: parent.width * .42; height: width
        name: "user"; color: Skin.muted; visible: photo.status !== Image.Ready
    }
    Image {
        id: photo; source: a.source; visible: false
        anchors.fill: parent; anchors.margins: 9
        fillMode: Image.PreserveAspectCrop; sourceSize: Qt.size(256, 256); asynchronous: true
    }
    Rectangle { id: hole; anchors.fill: photo; radius: width / 2; visible: false; layer.enabled: true }
    MultiEffect { anchors.fill: photo; source: photo; maskEnabled: true; maskSource: hole; visible: photo.status === Image.Ready }
    Halo { anchors.fill: parent; thickness: 1.8 }
}
