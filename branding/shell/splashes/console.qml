import QtQuick
import "skin.js" as Skin

// What is starting, as it would be written down.
Ground {
    id: root
    dim: .08
    readonly property var lines: ["opening the session", "starting the window manager", "calling the services", "drawing the desktop", "setting the bar and the dock", "ready"]
    Column {
        anchors { left: parent.left; leftMargin: 120 * root.u; verticalCenter: parent.verticalCenter } spacing: 13 * root.u
        Image { source: "images/mark.svg"; sourceSize: Qt.size(120 * root.u, 120 * root.u) }
        Item { width: 1; height: 16 * root.u }
        Repeater {
            model: root.lines
            Row {
                required property string modelData
                required property int index
                property int typed: 0
                visible: index <= root.stage; spacing: 16 * root.u
                NumberAnimation on typed { running: index <= root.stage; from: 0; to: modelData.length; duration: modelData.length * 16 }
                Text { text: index < root.stage ? "[ ok ]" : "[    ]"; color: index < root.stage ? Skin.success : Skin.muted; font.family: "JetBrains Mono"; font.pixelSize: 24 * root.u }
                Text { text: modelData.slice(0, typed); color: Skin.text; font.family: "JetBrains Mono"; font.pixelSize: 24 * root.u }
                Rectangle { visible: index === root.stage; width: 12 * root.u; height: 26 * root.u; anchors.verticalCenter: parent.verticalCenter; color: Skin.line; SequentialAnimation on opacity { loops: Animation.Infinite; PropertyAction { value: 1 } PauseAnimation { duration: 420 } PropertyAction { value: 0 } PauseAnimation { duration: 320 } } }
            }
        }
    }
    Image { anchors { right: parent.right; bottom: parent.bottom; margins: 70 * root.u } source: "images/wordmark.svg"; sourceSize.width: 260 * root.u; opacity: .8 }
}
