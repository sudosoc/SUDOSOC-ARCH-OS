import QtQuick
import "skin.js" as Skin

// The stroke of the mark. It stands at the left of the one that is chosen.
Rectangle {
    width: 4; height: 18; radius: 2; color: Skin.line; antialiasing: true
    transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.3, 0, 3, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
}
