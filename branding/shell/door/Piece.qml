import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import "skin.js" as Skin

// One thing on the lock screen: a clock, the weather, what is playing. "w" is
// what was chosen for it: {k, style, x, y, s, ink, text}. x and y run from 0 to
// 1 over the room that is left, so a piece is always whole and on the screen.
Item {
    id: p
    required property var w
    required property date now
    property var facts: ({})
    property real unit: 1                    // of the screen, 1 at 1080 lines
    property bool edit: false
    signal ask(string what)
    readonly property string style: w.style || ""
    readonly property real k: unit * (w.s || 1)
    readonly property color ink: ({ red: Skin.line, blue: Skin.link, grey: Skin.muted, white: "#F4F1EA" })[w.ink] || Skin.text
    readonly property var loc: Qt.locale("en_US")
    readonly property bool there: edit || (hold.item && hold.item.there !== false)
    implicitWidth: hold.item ? hold.item.implicitWidth : 0
    implicitHeight: hold.item ? hold.item.implicitHeight : 0
    visible: there
    Loader { id: hold; sourceComponent: ({ clock: clock, date: date, calendar: calendar, weather: weather, media: media, battery: battery, network: network, status: status, text: words, logo: logo })[p.w.k] || null }

    component Head: Text { color: p.ink; font.family: Skin.head; font.weight: Font.DemiBold; textFormat: Text.PlainText; style: Text.Raised; styleColor: "#59000000" }
    component Body: Text { color: p.ink; font.family: Skin.body; textFormat: Text.PlainText; style: Text.Raised; styleColor: "#59000000" }
    component Slab: Plate { cut: 14 * p.k; fill: Qt.alpha(Skin.bg, .72); line: Skin.border }
    component Slash: Rectangle { id: sl; color: Skin.line; transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.34, 0, sl.height * .17, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } }

    component Hand: Rectangle {
        id: hand
        property real tail: 0
        property real turn: 0
        x: (parent.width - width) / 2; y: parent.height / 2 - height + tail
        transform: Rotation { origin.x: hand.width / 2; origin.y: hand.height - hand.tail; angle: hand.turn }
    }

    Component {
        id: clock
        Loader { sourceComponent: ({ stacked: stacked, slash: slashed, thin: thin, analog: analog, words: said, binary: binary, mono: mono })[p.style] || big }
    }
    Component { id: big; Head { text: Qt.formatTime(p.now, "hh:mm"); font.pixelSize: 184 * p.k; lineHeight: .84 } }
    Component { id: thin; Head { text: Qt.formatTime(p.now, "hh:mm"); font.pixelSize: 150 * p.k; font.weight: Font.Light; font.letterSpacing: 6 * p.k } }
    Component { id: mono; Head { text: Qt.formatTime(p.now, "hh:mm:ss"); font.family: "JetBrains Mono"; font.weight: Font.Medium; font.pixelSize: 84 * p.k } }
    Component {
        id: stacked
        Column {
            spacing: -34 * p.k
            Head { text: Qt.formatTime(p.now, "hh"); font.pixelSize: 220 * p.k; lineHeight: .9 }
            Head { text: Qt.formatTime(p.now, "mm"); font.pixelSize: 220 * p.k; lineHeight: .9; color: p.w.ink ? p.ink : Skin.line }
        }
    }
    Component {
        id: slashed
        Row {
            spacing: 34 * p.k
            Head { text: Qt.formatTime(p.now, "hh"); font.pixelSize: 200 * p.k }
            Slash { width: 12 * p.k; height: 168 * p.k; anchors.verticalCenter: parent.verticalCenter }
            Head { text: Qt.formatTime(p.now, "mm"); font.pixelSize: 200 * p.k }
        }
    }
    Component {
        id: said
        Column {
            readonly property var n: ["twelve", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
            readonly property int five: Math.round(p.now.getMinutes() / 5) % 12
            readonly property int hour: (p.now.getHours() + (p.now.getMinutes() > 32 ? 1 : 0)) % 12
            readonly property string part: ["", "five past", "ten past", "quarter past", "twenty past", "twenty-five past", "half past", "twenty-five to", "twenty to", "quarter to", "ten to", "five to"][five]
            spacing: -8 * p.k
            Head { text: "It is"; font.pixelSize: 42 * p.k; font.weight: Font.Light }
            Head { visible: text !== ""; text: parent.part; font.pixelSize: 82 * p.k; color: p.w.ink ? p.ink : Skin.line }
            Head { text: parent.n[parent.hour] + (parent.five === 0 ? " o'clock" : ""); font.pixelSize: 118 * p.k }
        }
    }
    Component {
        id: binary
        Row {
            spacing: 14 * p.k
            Repeater {
                model: Array.from(Qt.formatTime(p.now, "hhmmss"))
                Column {
                    required property string modelData
                    required property int index
                    spacing: 10 * p.k; rightPadding: index % 2 && index < 5 ? 22 * p.k : 0
                    Repeater { model: 4; Plate { required property int index; readonly property bool on: (Number(parent.modelData) >> (3 - index)) & 1; width: 38 * p.k; height: 38 * p.k; cut: 9 * p.k; slash: false; fill: on ? Skin.line : Qt.alpha(Skin.surface2, .6); line: on ? Skin.line : Skin.border } }
                    Head { anchors.horizontalCenter: undefined; width: 38 * p.k; horizontalAlignment: Text.AlignHCenter; text: parent.modelData; font.pixelSize: 24 * p.k }
                }
            }
        }
    }
    Component {
        id: analog
        Item {
            id: face
            implicitWidth: 330 * p.k; implicitHeight: implicitWidth
            readonly property real c: implicitWidth / 2
            readonly property real m: p.now.getMinutes() + p.now.getSeconds() / 60
            Rectangle { anchors.fill: parent; radius: width / 2; color: Qt.alpha(Skin.bg, .6); border.color: Skin.border; border.width: 1.5 }
            Repeater { model: 60; Rectangle { required property int index; readonly property bool five: index % 5 === 0; x: face.c - width / 2; y: 12 * p.k; width: (five ? 4 : 1.5) * p.k; height: (five ? 20 : 9) * p.k; color: index === 0 ? Skin.line : five ? p.ink : Skin.muted; transform: Rotation { origin.x: (five ? 2 : .75) * p.k; origin.y: face.c - 12 * p.k; angle: index * 6 } } }
            Hand { width: 9 * p.k; height: face.c * .5; color: p.ink; turn: ((p.now.getHours() % 12) + face.m / 60) * 30 }
            Hand { width: 5 * p.k; height: face.c * .74; color: p.ink; turn: face.m * 6 }
            Hand { width: 2.4 * p.k; tail: 24 * p.k; height: face.c * .86 + tail; color: Skin.line; turn: p.now.getSeconds() * 6 }
            Rectangle { anchors.centerIn: parent; width: 14 * p.k; height: width; radius: width / 2; color: Skin.line }
        }
    }
    Component {
        id: date
        Loader { sourceComponent: p.style === "stacked" ? tall : p.style === "chip" ? chip : line }
    }
    Component { id: line; Row { spacing: 18 * p.k; Slash { width: 46 * p.k; height: 3 * p.k; anchors.verticalCenter: parent.verticalCenter } Head { text: p.loc.toString(p.now, "dddd, d MMMM"); font.weight: Font.Medium; font.pixelSize: 30 * p.k } } }
    Component { id: tall; Column { spacing: -4 * p.k; Head { text: p.loc.toString(p.now, "dddd"); font.pixelSize: 54 * p.k } Head { text: p.loc.toString(p.now, "d MMMM yyyy"); font.weight: Font.Light; font.pixelSize: 32 * p.k; color: Skin.muted } } }
    Component { id: chip; Item { implicitWidth: c.implicitWidth + 40 * p.k; implicitHeight: 48 * p.k; Slab { anchors.fill: parent; cut: 10 * p.k } Head { id: c; anchors.centerIn: parent; text: p.loc.toString(p.now, "ddd d MMM"); font.pixelSize: 22 * p.k } } }
    Component {
        id: calendar
        Item {
            readonly property date first: new Date(p.now.getFullYear(), p.now.getMonth(), 1)
            readonly property int start: Number(p.w.start ?? 6)            // Saturday, where he lives
            readonly property int skip: (first.getDay() - start + 7) % 7
            readonly property int many: new Date(p.now.getFullYear(), p.now.getMonth() + 1, 0).getDate()
            id: cal
            implicitWidth: 7 * 44 * p.k + 36 * p.k; implicitHeight: g.implicitHeight + 84 * p.k
            Slab { anchors.fill: parent }
            Head { x: 24 * p.k; y: 16 * p.k; text: p.loc.toString(p.now, "MMMM yyyy"); font.pixelSize: 21 * p.k }
            Grid {
                id: g
                columns: 7; x: 18 * p.k; y: 56 * p.k
                Repeater { model: 7; Body { required property int index; width: 44 * p.k; height: 26 * p.k; horizontalAlignment: Text.AlignHCenter; text: ["S", "M", "T", "W", "T", "F", "S"][(index + cal.start) % 7]; color: Skin.muted; font.pixelSize: 14 * p.k } }
                Repeater {
                    model: cal.skip + cal.many
                    Item {
                        required property int index
                        readonly property int d: index - cal.skip + 1
                        width: 44 * p.k; height: 34 * p.k
                        Plate { anchors.centerIn: parent; width: 34 * p.k; height: 30 * p.k; cut: 7 * p.k; slash: false; fill: Skin.accent; line: Skin.line; visible: parent.d === p.now.getDate() }
                        Body { anchors.centerIn: parent; visible: parent.d > 0; text: parent.d; color: parent.d === p.now.getDate() ? "#FFFFFF" : p.ink; font.pixelSize: 16 * p.k }
                    }
                }
            }
        }
    }
    Component {
        id: weather
        Item {
            property bool there: !!p.facts.weather
            readonly property var f: p.facts.weather || ({ now: 24, sky: "partly", says: "Partly cloudy", place: "Your city", days: [] })
            implicitWidth: (p.style === "days" ? Math.max(line_.implicitWidth, days.implicitWidth) : line_.implicitWidth) + 48 * p.k
            implicitHeight: (p.style === "days" && f.days.length ? 190 : 96) * p.k
            Slab { anchors.fill: parent; visible: p.style !== "plain" }
            Row {
                id: line_
                x: 24 * p.k; y: 18 * p.k; spacing: 18 * p.k
                Glyph { name: parent.parent.f.sky; width: 58 * p.k; height: width; weight: 1.5; color: p.ink }
                Head { text: Math.round(parent.parent.f.now) + "°"; font.pixelSize: 54 * p.k; anchors.verticalCenter: parent.verticalCenter }
                Column { anchors.verticalCenter: parent.verticalCenter; Body { text: line_.parent.f.says; font.pixelSize: 18 * p.k } Body { text: line_.parent.f.place; color: Skin.muted; font.pixelSize: 15 * p.k } }
            }
            Row {
                id: days
                visible: p.style === "days"; x: 24 * p.k; y: 98 * p.k; spacing: 26 * p.k
                Repeater { model: p.style === "days" ? days.parent.f.days : []; Column { required property var modelData; spacing: 3 * p.k; Body { text: modelData.day; color: Skin.muted; font.pixelSize: 14 * p.k } Glyph { name: modelData.sky; width: 26 * p.k; height: width; color: p.ink } Body { text: Math.round(modelData.high) + "° " + Math.round(modelData.low) + "°"; font.pixelSize: 15 * p.k } } }
            }
        }
    }
    Component {
        id: media
        Item {
            id: med
            property bool there: !!p.facts.media
            readonly property var f: p.facts.media || ({ title: "What is playing", artist: "Shows here", on: true, art: "" })
            implicitWidth: 430 * p.k; implicitHeight: 112 * p.k
            Slab { anchors.fill: parent }
            Rectangle { x: 14 * p.k; y: 14 * p.k; width: 84 * p.k; height: width; color: Skin.surface2; Glyph { anchors.centerIn: parent; name: "music"; width: 38 * p.k; height: width; color: Skin.muted } Image { anchors.fill: parent; source: med.f.art || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(168, 168) } }
            Column {
                x: 114 * p.k; y: 14 * p.k; width: parent.width - x - 16 * p.k; spacing: 0
                Head { width: parent.width; elide: Text.ElideRight; text: med.f.title; font.pixelSize: 19 * p.k }
                Body { width: parent.width; elide: Text.ElideRight; text: med.f.artist; color: Skin.muted; font.pixelSize: 15 * p.k }
                Row {
                    topPadding: 5 * p.k; spacing: 2
                    SlantButton { width: 54 * p.k; height: 32 * p.k; glyph: "back"; label: "Previous"; onClicked: p.ask("media previous") }
                    SlantButton { width: 54 * p.k; height: 32 * p.k; glyph: med.f.on ? "pause" : "play"; label: med.f.on ? "Pause" : "Play"; onClicked: p.ask("media toggle") }
                    SlantButton { width: 54 * p.k; height: 32 * p.k; glyph: "skip"; label: "Next"; onClicked: p.ask("media next") }
                }
            }
        }
    }
    component Small: Row {
        property string glyph
        property string says
        spacing: 10 * p.k
        Glyph { name: parent.glyph; width: 26 * p.k; height: width; color: p.ink; anchors.verticalCenter: parent.verticalCenter }
        Head { text: parent.says; font.pixelSize: 21 * p.k; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
    }
    Component { id: battery; Small { property bool there: p.facts.battery !== undefined && p.facts.battery !== null; glyph: p.facts.charging ? "charging" : "battery"; says: (p.facts.battery ?? 80) + "%" } }
    Component { id: network; Small { property bool there: !!p.facts.network; glyph: p.facts.wired ? "nodes" : p.facts.network === "Offline" ? "wifi-off" : "wifi"; says: p.facts.network || "Your network" } }
    Component {
        id: status
        Column {
            spacing: 6 * p.k
            Row {
                spacing: 12 * p.k
                Slash { width: 7 * p.k; height: 20 * p.k; color: p.facts.mode === "lab" ? Skin.warning : Skin.success; anchors.verticalCenter: parent.verticalCenter }
                Head { text: p.facts.mode === "lab" ? "LAB" : "LOCKED"; font.pixelSize: 21 * p.k }
            }
            Body { text: (p.facts.host || "sudosoc") + (p.facts.up ? "   up " + p.facts.up : ""); color: Skin.muted; font.pixelSize: 16 * p.k }
        }
    }
    Component { id: words; Head { text: p.w.text || "Your words"; font.pixelSize: 34 * p.k; font.family: p.style === "mono" ? "JetBrains Mono" : p.style === "body" ? Skin.body : Skin.head; font.weight: p.style === "light" ? Font.Light : Font.DemiBold } }
    Component { id: logo; Image { source: p.style === "word" ? "images/lockup.svg" : "images/mark.svg"; sourceSize.height: (p.style === "word" ? 44 : 120) * p.k } }
}
