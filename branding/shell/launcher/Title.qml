import QtQuick
import "skin.js" as Skin

// The word at the head of the menu: the logo, the user's name or words of his
// own, and what moves over it.
Item {
    id: t
    property string mode: "logo"        // logo user text none
    property string words
    property string effect: "none"      // none scan glitch type decode pulse
    property bool again: true
    property string letters: "normal"
    property bool live: false           // only while someone can see it
    readonly property bool logo: mode === "logo"
    readonly property string says: logo ? "SUDOSOC" : words
    readonly property int px: letters === "small" ? 19 : letters === "large" ? 31 : 25
    property real p: 1
    visible: mode !== "none"
    implicitHeight: visible ? px * 1.5 : 0
    clip: true

    readonly property bool wipes: effect === "scan" || effect === "type"
    readonly property real edge: effect === "type" ? Math.floor(p * says.length) / Math.max(1, says.length) : p
    // Letters that have not been found yet are noise.
    property string noise: says
    readonly property bool finding: effect === "decode" && p < 1
    onPChanged: if (finding) {
        const k = "01<>/#$%&=+*?[]{}ABCDEF";
        let s = "";
        for (let i = 0; i < says.length; ++i) s += i < p * says.length || says[i] === " " ? says[i] : k[Math.floor(Math.random() * k.length)];
        noise = s;
    }

    component Face: Item {
        property color ink: Skin.text
        width: t.width; height: t.height
        Image {
            visible: t.logo && !t.finding
            anchors.verticalCenter: parent.verticalCenter
            source: "../images/wordmark.svg"; sourceSize.width: Math.round(t.px * 6)
        }
        Text {
            visible: !t.logo || t.finding
            anchors.verticalCenter: parent.verticalCenter; width: parent.width
            text: t.finding ? t.noise : t.says; textFormat: Text.PlainText; color: parent.ink
            font.family: Skin.head; font.pixelSize: t.px; font.weight: Font.Bold
            fontSizeMode: Text.HorizontalFit; minimumPixelSize: 11; elide: Text.ElideRight
        }
    }
    readonly property real wide: logo ? px * 6 : Math.min(width, measure.width)
    TextMetrics { id: measure; text: t.says; font.family: Skin.head; font.pixelSize: t.px; font.weight: Font.Bold }

    Item {
        id: shown
        width: t.wipes && t.p < 1 ? t.wide * t.edge : t.width; height: t.height; clip: true
        Face { id: face; x: slip.on ? 1 : 0; opacity: breath.running ? breath.v : 1 }
    }
    // glitch: two copies torn off to the sides, a slice at a time
    Item {
        id: slip
        property bool on: false
        property real y0: 0
        visible: on; anchors.fill: parent
        Item { y: slip.y0; width: parent.width; height: t.height * .34; clip: true; Rectangle { anchors.fill: parent; radius: Skin.rb; color: Skin.bg; opacity: .8 } Face { x: 5; y: -slip.y0; ink: Skin.line } }
        Item { y: (slip.y0 + t.height * .5) % t.height; width: parent.width; height: t.height * .2; clip: true; Face { x: -5; y: -parent.y; ink: Skin.link; opacity: .8 } }
    }
    Rectangle {                         // the light that uncovers it
        visible: t.effect === "scan" && t.p < 1
        x: t.wide * t.p; width: 3; height: t.height; color: Skin.line
        transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.3, 0, t.height * .15, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
        Rectangle { anchors.right: parent.left; width: 26; height: parent.height; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Qt.alpha(Skin.line, .5) } } }
    }
    Rectangle { visible: t.effect === "type" && t.live && (t.p < 1 || Math.floor(tick.n / 5) % 2 === 0); x: Math.min(t.width - 10, t.wide * (t.p < 1 ? t.edge : 1) + 5); anchors.verticalCenter: parent.verticalCenter; width: 9; height: t.px * .85; color: Skin.line }

    SequentialAnimation {
        id: breath
        property real v: 1
        running: t.live && t.effect === "pulse"; loops: Animation.Infinite
        NumberAnimation { target: breath; property: "v"; to: .45; duration: Skin.slow; easing.type: Easing.InOutSine }
        NumberAnimation { target: breath; property: "v"; to: 1; duration: Skin.slow; easing.type: Easing.InOutSine }
    }
    NumberAnimation { id: go; target: t; property: "p"; from: 0; to: 1; duration: t.effect === "decode" ? 1100 : t.effect === "type" ? 900 : 700; easing.type: t.effect === "scan" ? Easing.InOutQuad : Easing.Linear }
    Timer {
        id: tick
        property int n: 0
        interval: 100; repeat: true; running: t.live && (t.effect === "glitch" || t.effect === "type")
        onTriggered: {
            n++;
            if (t.effect !== "glitch") return;
            const k = n % (t.again ? 55 : 100000);
            slip.on = k < 7 && k % 2 === 1;
            slip.y0 = Math.random() * t.height * .6;
        }
    }
    Timer { interval: 8000; repeat: true; running: t.live && t.again; onTriggered: t.play() }
    function play() {
        p = 1; slip.on = false; tick.n = 0;
        if (["scan", "type", "decode"].includes(effect)) go.restart(); else go.stop();
    }
    onLiveChanged: if (live) play()
    onEffectChanged: if (live) play()
}
