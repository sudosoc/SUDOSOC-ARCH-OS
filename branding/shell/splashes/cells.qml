import QtQuick
import QtQuick.Shapes
import "skin.js" as Skin

// Cells that close around the mark, a ring for each part that is ready.
Ground {
    id: root
    Item {
        id: hive
        anchors.fill: parent
        readonly property real s: 62 * root.u
        readonly property var cells: { const l = []; for (let q = -8; q <= 8; ++q) for (let r = -5; r <= 5; ++r) { const d = Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)); if (d > 1 && d < 9) l.push([q, r, d]) } return l }
        Repeater {
            model: hive.cells
            Shape {
                id: c
                required property var modelData
                readonly property int ring: modelData[2] - 1
                readonly property bool on: ring <= root.stage
                x: hive.width / 2 + hive.s * 1.5 * modelData[0]; y: hive.height / 2 - 40 * root.u + hive.s * 1.732 * (modelData[1] + modelData[0] / 2)
                opacity: on ? Math.max(.14, 1 - ring * .13) : .10
                scale: on ? 1 : .8
                Behavior on opacity { SequentialAnimation { PauseAnimation { duration: (Math.abs(c.modelData[0] * 7 + c.modelData[1] * 3) % 9) * 45 } NumberAnimation { duration: 320 } } }
                Behavior on scale { SequentialAnimation { PauseAnimation { duration: (Math.abs(c.modelData[0] * 7 + c.modelData[1] * 3) % 9) * 45 } NumberAnimation { duration: 380; easing.type: Easing.OutBack } } }
                ShapePath {
                    strokeColor: c.on ? Skin.line : Skin.border; strokeWidth: 1.4 * root.u; fillColor: c.on && (c.modelData[0] * 5 + c.modelData[1] * 11) % 7 === 0 ? Qt.alpha(Skin.accent, .5) : Qt.alpha(Skin.surface, .4)
                    PathPolyline { path: { const l = []; for (let i = 0; i < 7; ++i) l.push(Qt.point(Math.cos(i * Math.PI / 3) * hive.s * .93, Math.sin(i * Math.PI / 3) * hive.s * .93)); return l } }
                }
            }
        }
    }
    Image { anchors.centerIn: parent; anchors.verticalCenterOffset: -46 * root.u; source: "images/mark.svg"; sourceSize: Qt.size(170 * root.u, 170 * root.u) }
    Image { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 90 * root.u } source: "images/wordmark.svg"; sourceSize.width: 300 * root.u }
}
