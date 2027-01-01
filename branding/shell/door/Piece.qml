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
    component Slab: Plate { size: "card"; fill: Qt.alpha(Skin.bg, .72); line: Skin.border }
    component Slash: Rectangle { id: sl; color: Skin.line; transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.34, 0, sl.height * .17, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } }

    // A ring that is as full as part, from the top.
    component Ring: Shape {
        id: ring
        property real part: 1
        property real wide: 6 * p.k
        property color ink: Skin.line
        preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeColor: Qt.alpha(Skin.surface2, .8); strokeWidth: ring.wide; fillColor: Qt.alpha(Skin.bg, .5); PathAngleArc { centerX: ring.width / 2; centerY: ring.height / 2; radiusX: (ring.width - ring.wide) / 2; radiusY: radiusX; startAngle: 0; sweepAngle: 360 } }
        ShapePath { strokeColor: ring.ink; strokeWidth: ring.wide; fillColor: "transparent"; capStyle: ShapePath.RoundCap; PathAngleArc { centerX: ring.width / 2; centerY: ring.height / 2; radiusX: (ring.width - ring.wide) / 2; radiusY: radiusX; startAngle: -90; sweepAngle: Math.max(.1, 360 * ring.part) } }
    }

    component Hand: Rectangle {
        id: hand
        property real tail: 0
        property real turn: 0
        x: (parent.width - width) / 2; y: parent.height / 2 - height + tail
        transform: Rotation { origin.x: hand.width / 2; origin.y: hand.height - hand.tail; angle: hand.turn }
    }

    Component {
        id: clock
        Loader { sourceComponent: ({ stacked: stacked, slash: slashed, thin: thin, analog: analog, words: said, binary: binary, mono: mono, ring: ringed, flip: flip, dots: dots })[p.style] || big }
    }
    // The seconds go round the time.
    Component {
        id: ringed
        Item {
            implicitWidth: 340 * p.k; implicitHeight: implicitWidth
            Ring { anchors.fill: parent; wide: 7 * p.k; part: (p.now.getSeconds() + 1) / 60 }
            Head { id: rt; anchors.centerIn: parent; text: Qt.formatTime(p.now, "hh:mm"); font.pixelSize: 84 * p.k }
            Body { anchors { horizontalCenter: parent.horizontalCenter; top: rt.bottom; topMargin: -6 * p.k } text: p.loc.toString(p.now, "dddd"); color: Skin.muted; font.pixelSize: 20 * p.k }
        }
    }
    Component {
        id: flip
        Row {
            spacing: 14 * p.k
            Repeater {
                model: [Qt.formatTime(p.now, "hh"), Qt.formatTime(p.now, "mm")]
                Item {
                    id: leaf
                    required property string modelData
                    property string says: modelData
                    width: 210 * p.k; height: 200 * p.k
                    onModelDataChanged: if (p.edit) says = modelData; else turn.restart()
                    SequentialAnimation { id: turn; NumberAnimation { target: fold; property: "angle"; to: 90; duration: 160; easing.type: Easing.InCubic } ScriptAction { script: leaf.says = leaf.modelData } NumberAnimation { target: fold; property: "angle"; from: -90; to: 0; duration: 220; easing.type: Easing.OutCubic } }
                    transform: Rotation { id: fold; origin.x: leaf.width / 2; origin.y: leaf.height / 2; axis { x: 1; y: 0; z: 0 } }
                    Slab { anchors.fill: parent }
                    Head { anchors.centerIn: parent; text: leaf.says; font.pixelSize: 150 * p.k }
                    Rectangle { anchors.verticalCenter: parent.verticalCenter; x: 1; width: parent.width - 2; height: Math.max(1, 2 * p.k); color: Skin.bg; opacity: .8 }
                }
            }
        }
    }
    Component {
        id: dots
        Row {
            spacing: 18 * p.k
            Repeater {
                model: Array.from(Qt.formatTime(p.now, "hhmm"))
                Grid {
                    id: fig
                    required property string modelData
                    required property int index
                    readonly property var rows: ({ 0: [7, 5, 5, 5, 7], 1: [2, 6, 2, 2, 7], 2: [7, 1, 7, 4, 7], 3: [7, 1, 7, 1, 7], 4: [5, 5, 7, 1, 1], 5: [7, 4, 7, 1, 7], 6: [7, 4, 7, 5, 7], 7: [7, 1, 1, 1, 1], 8: [7, 5, 7, 5, 7], 9: [7, 5, 7, 1, 7] })[modelData]
                    columns: 3; spacing: 7 * p.k; rightPadding: index === 1 ? 26 * p.k : 0
                    Repeater { model: 15; Rectangle { required property int index; width: 24 * p.k; height: width; radius: width / 2; readonly property bool on: fig.rows[Math.floor(index / 3)] >> (2 - index % 3) & 1; color: on ? (fig.index > 1 && !p.w.ink ? Skin.line : p.ink) : Qt.alpha(Skin.surface2, .45) } }
                }
            }
        }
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
            Head { text: "It is"; font.pixelSize: 40 * p.k; font.weight: Font.Light }
            Head { visible: text !== ""; text: parent.part; font.pixelSize: 84 * p.k; color: p.w.ink ? p.ink : Skin.line }
            Head { text: parent.n[parent.hour] + (parent.five === 0 ? " o'clock" : ""); font.pixelSize: 120 * p.k }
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
                    Repeater { model: 4; Plate { required property int index; readonly property bool on: (Number(parent.modelData) >> (3 - index)) & 1; width: 38 * p.k; height: 38 * p.k; size: "card"; fill: on ? Skin.line : Qt.alpha(Skin.surface2, .6); line: on ? Skin.line : Skin.border } }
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
        Loader { sourceComponent: ({ stacked: tall, chip: chip, number: number, page: page })[p.style] || line }
    }
    Component { id: line; Row { spacing: 18 * p.k; Slash { width: 46 * p.k; height: 3 * p.k; anchors.verticalCenter: parent.verticalCenter } Head { text: p.loc.toString(p.now, "dddd, d MMMM"); font.weight: Font.Medium; font.pixelSize: 32 * p.k } } }
    Component { id: number; Row { spacing: 20 * p.k; Head { id: dn; text: p.now.getDate(); font.pixelSize: 150 * p.k; lineHeight: .84 } Slash { width: 8 * p.k; height: 104 * p.k; anchors.verticalCenter: parent.verticalCenter } Column { anchors.verticalCenter: parent.verticalCenter; spacing: -4 * p.k; Head { text: p.loc.toString(p.now, "MMMM"); font.pixelSize: 40 * p.k } Head { text: p.loc.toString(p.now, "dddd"); font.weight: Font.Light; font.pixelSize: 32 * p.k; color: Skin.muted } } } }
    Component { id: page; Item { implicitWidth: 170 * p.k; implicitHeight: 190 * p.k; Slab { anchors.fill: parent } Rectangle { x: 14 * p.k; y: 44 * p.k; width: parent.width - 2 * x; height: Math.max(1, 2 * p.k); color: Skin.line } Head { anchors.horizontalCenter: parent.horizontalCenter; y: 12 * p.k; text: p.loc.toString(p.now, "MMMM"); font.pixelSize: 20 * p.k; color: Skin.muted } Head { anchors.horizontalCenter: parent.horizontalCenter; y: 40 * p.k; text: p.now.getDate(); font.pixelSize: 84 * p.k } Body { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 12 * p.k } text: p.loc.toString(p.now, "dddd"); font.pixelSize: 16 * p.k; color: Skin.muted } } }
    Component { id: tall; Column { spacing: -4 * p.k; Head { text: p.loc.toString(p.now, "dddd"); font.pixelSize: 54 * p.k } Head { text: p.loc.toString(p.now, "d MMMM yyyy"); font.weight: Font.Light; font.pixelSize: 32 * p.k; color: Skin.muted } } }
    Component { id: chip; Item { implicitWidth: c.implicitWidth + 40 * p.k; implicitHeight: 48 * p.k; Slab { anchors.fill: parent; size: "card" } Head { id: c; anchors.centerIn: parent; text: p.loc.toString(p.now, "ddd d MMM"); font.pixelSize: 24 * p.k } } }
    Component {
        id: calendar
        Loader { sourceComponent: p.style === "week" ? week : month }
    }
    Component {
        id: week
        Row {
            readonly property int start: Number(p.w.start ?? 6)
            readonly property date first: new Date(p.now.getFullYear(), p.now.getMonth(), p.now.getDate() - (p.now.getDay() - start + 7) % 7)
            id: wk
            spacing: 8 * p.k
            Repeater {
                model: 7
                Item {
                    required property int index
                    readonly property date d: new Date(wk.first.getFullYear(), wk.first.getMonth(), wk.first.getDate() + index)
                    readonly property bool today: d.getDate() === p.now.getDate()
                    width: 62 * p.k; height: 84 * p.k
                    Plate { anchors.fill: parent; size: "card"; fill: parent.today ? Skin.accent : Qt.alpha(Skin.bg, .6); line: parent.today ? Skin.line : Skin.border }
                    Body { anchors.horizontalCenter: parent.horizontalCenter; y: 10 * p.k; text: p.loc.toString(parent.d, "ddd"); font.pixelSize: 14 * p.k; color: parent.today ? "#FFFFFF" : Skin.muted }
                    Head { anchors.horizontalCenter: parent.horizontalCenter; y: 32 * p.k; text: parent.d.getDate(); font.pixelSize: 32 * p.k; color: parent.today ? "#FFFFFF" : p.ink }
                }
            }
        }
    }
    Component {
        id: month
        Item {
            readonly property date first: new Date(p.now.getFullYear(), p.now.getMonth(), 1)
            readonly property int start: Number(p.w.start ?? 6)            // Saturday, where he lives
            readonly property int skip: (first.getDay() - start + 7) % 7
            readonly property int many: new Date(p.now.getFullYear(), p.now.getMonth() + 1, 0).getDate()
            id: cal
            implicitWidth: 7 * 44 * p.k + 36 * p.k; implicitHeight: g.implicitHeight + 84 * p.k
            Slab { anchors.fill: parent; visible: p.style !== "plain" }
            Head { x: 24 * p.k; y: 16 * p.k; text: p.loc.toString(p.now, "MMMM yyyy"); font.pixelSize: 20 * p.k }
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
                        Plate { anchors.centerIn: parent; width: 34 * p.k; height: 30 * p.k; size: "card"; fill: Skin.accent; line: Skin.line; visible: parent.d === p.now.getDate() }
                        Body { anchors.centerIn: parent; visible: parent.d > 0; text: parent.d; color: parent.d === p.now.getDate() ? "#FFFFFF" : p.ink; font.pixelSize: 16 * p.k }
                    }
                }
            }
        }
    }
    Component {
        id: weather
        Loader { property bool there: !!p.facts.weather; sourceComponent: p.style === "big" ? skyBig : p.style === "line" ? skyLine : skyCard }
    }
    Component {
        id: skyBig
        Row {
            readonly property var f: p.facts.weather || ({ now: 24, sky: "partly", says: "Partly cloudy", place: "Your city" })
            id: sb
            spacing: 24 * p.k
            Glyph { name: sb.f.sky; width: 130 * p.k; height: width; weight: 1.2; color: p.ink; anchors.verticalCenter: parent.verticalCenter }
            Column { spacing: -12 * p.k; Head { text: Math.round(sb.f.now) + "°"; font.pixelSize: 120 * p.k; lineHeight: .9 } Head { text: sb.f.says; font.pixelSize: 32 * p.k; font.weight: Font.Light } }
        }
    }
    Component { id: skyLine; Small { readonly property var f: p.facts.weather || ({ now: 24, sky: "partly", says: "Partly cloudy" }); glyph: f.sky; says: Math.round(f.now) + "°  " + f.says } }
    Component {
        id: skyCard
        Item {
            readonly property var f: p.facts.weather || ({ now: 24, sky: "partly", says: "Partly cloudy", place: "Your city", days: [] })
            implicitWidth: (p.style === "days" ? Math.max(line_.implicitWidth, days.implicitWidth) : line_.implicitWidth) + 48 * p.k
            implicitHeight: (p.style === "days" && f.days.length ? 190 : 96) * p.k
            Slab { anchors.fill: parent; visible: p.style !== "plain" }
            Row {
                id: line_
                x: 24 * p.k; y: 18 * p.k; spacing: 18 * p.k
                Glyph { name: parent.parent.f.sky; width: 58 * p.k; height: width; weight: 1.5; color: p.ink }
                Head { text: Math.round(parent.parent.f.now) + "°"; font.pixelSize: 54 * p.k; anchors.verticalCenter: parent.verticalCenter }
                Column { anchors.verticalCenter: parent.verticalCenter; Body { text: line_.parent.f.says; font.pixelSize: 16 * p.k } Body { text: line_.parent.f.place; color: Skin.muted; font.pixelSize: 14 * p.k } }
            }
            Row {
                id: days
                visible: p.style === "days"; x: 24 * p.k; y: 98 * p.k; spacing: 26 * p.k
                Repeater { model: p.style === "days" ? days.parent.f.days : []; Column { required property var modelData; spacing: 3 * p.k; Body { text: modelData.day; color: Skin.muted; font.pixelSize: 14 * p.k } Glyph { name: modelData.sky; width: 26 * p.k; height: width; color: p.ink } Body { text: Math.round(modelData.high) + "° " + Math.round(modelData.low) + "°"; font.pixelSize: 14 * p.k } } }
            }
        }
    }
    Component {
        id: media
        Loader { property bool there: !!p.facts.media; sourceComponent: p.style === "line" ? songLine : p.style === "cover" ? songCover : songCard }
    }
    Component { id: songLine; Small { glyph: "music"; says: p.facts.media ? p.facts.media.title + (p.facts.media.artist ? "  ·  " + p.facts.media.artist : "") : "What is playing" } }
    Component {
        id: songCover
        Column {
            id: cov
            readonly property var f: p.facts.media || ({ title: "What is playing", artist: "Shows here", on: true, art: "" })
            spacing: 10 * p.k; width: 300 * p.k
            Item { width: parent.width; height: width; Slab { anchors.fill: parent } Glyph { anchors.centerIn: parent; name: "music"; width: 90 * p.k; height: width; weight: 1.2; color: Skin.muted } Image { anchors { fill: parent; margins: 10 * p.k } source: cov.f.art || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(600, 600) } }
            Head { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: cov.f.title; font.pixelSize: 24 * p.k }
            Body { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: cov.f.artist; color: Skin.muted; font.pixelSize: 16 * p.k }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter; spacing: 4
                Push { width: 64 * p.k; height: 40 * p.k; glyph: "back"; label: "Previous"; onClicked: p.ask("media previous") }
                Push { width: 64 * p.k; height: 40 * p.k; glyph: cov.f.on ? "pause" : "play"; label: cov.f.on ? "Pause" : "Play"; onClicked: p.ask("media toggle") }
                Push { width: 64 * p.k; height: 40 * p.k; glyph: "skip"; label: "Next"; onClicked: p.ask("media next") }
            }
        }
    }
    Component {
        id: songCard
        Item {
            id: med
            readonly property var f: p.facts.media || ({ title: "What is playing", artist: "Shows here", on: true, art: "" })
            implicitWidth: 430 * p.k; implicitHeight: 112 * p.k
            Slab { anchors.fill: parent }
            Rectangle { x: 14 * p.k; y: 14 * p.k; width: 84 * p.k; height: width; color: Skin.surface2; Glyph { anchors.centerIn: parent; name: "music"; width: 38 * p.k; height: width; color: Skin.muted } Image { anchors.fill: parent; source: med.f.art || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(168, 168) } }
            Column {
                x: 114 * p.k; y: 14 * p.k; width: parent.width - x - 16 * p.k; spacing: 0
                Head { width: parent.width; elide: Text.ElideRight; text: med.f.title; font.pixelSize: 20 * p.k }
                Body { width: parent.width; elide: Text.ElideRight; text: med.f.artist; color: Skin.muted; font.pixelSize: 14 * p.k }
                Row {
                    topPadding: 5 * p.k; spacing: 2
                    Push { width: 54 * p.k; height: 32 * p.k; glyph: "back"; label: "Previous"; onClicked: p.ask("media previous") }
                    Push { width: 54 * p.k; height: 32 * p.k; glyph: med.f.on ? "pause" : "play"; label: med.f.on ? "Pause" : "Play"; onClicked: p.ask("media toggle") }
                    Push { width: 54 * p.k; height: 32 * p.k; glyph: "skip"; label: "Next"; onClicked: p.ask("media next") }
                }
            }
        }
    }
    component Small: Row {
        property string glyph
        property string says
        spacing: 10 * p.k
        Glyph { name: parent.glyph; width: 26 * p.k; height: width; color: p.ink; anchors.verticalCenter: parent.verticalCenter }
        Head { text: parent.says; font.pixelSize: 20 * p.k; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
    }
    component Chip: Item {
        property string glyph
        property string says
        property color tone: p.ink
        implicitWidth: cr.implicitWidth + 36 * p.k; implicitHeight: 48 * p.k
        Plate { anchors.fill: parent; size: "window"; fill: Qt.alpha(Skin.bg, .72); line: Skin.border }
        Row { id: cr; anchors.centerIn: parent; spacing: 10 * p.k; Glyph { name: parent.parent.glyph; width: 22 * p.k; height: width; color: parent.parent.tone; anchors.verticalCenter: parent.verticalCenter } Head { text: parent.parent.says; font.pixelSize: 20 * p.k; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter } }
    }
    readonly property int power: facts.battery ?? 80
    readonly property color strength: facts.charging ? Skin.success : power <= 15 ? Skin.line : power <= 30 ? Skin.warning : ink
    Component { id: battery; Loader { property bool there: p.facts.battery !== undefined && p.facts.battery !== null; sourceComponent: ({ ring: batRing, cell: batCell, bars: batBars, chip: batChip, words: batWords })[p.style] || batSmall } }
    Component { id: batSmall; Small { glyph: p.facts.charging ? "charging" : "battery"; says: p.power + "%" } }
    Component { id: batChip; Chip { glyph: p.facts.charging ? "charging" : "battery"; says: p.power + "%"; tone: p.strength } }
    Component { id: batWords; Head { text: p.power + "% " + (p.facts.charging ? "and charging" : p.power <= 15 ? "left. Find a socket" : "left"); font.pixelSize: 32 * p.k; font.weight: Font.Light } }
    Component { id: batRing; Item { implicitWidth: 130 * p.k; implicitHeight: implicitWidth; Ring { anchors.fill: parent; wide: 9 * p.k; part: p.power / 100; ink: p.strength } Column { anchors.centerIn: parent; spacing: -4 * p.k; Head { anchors.horizontalCenter: parent.horizontalCenter; text: p.power; font.pixelSize: 40 * p.k } Glyph { anchors.horizontalCenter: parent.horizontalCenter; name: p.facts.charging ? "charging" : "battery"; width: 20 * p.k; height: width; color: Skin.muted } } } }
    Component {
        id: batCell
        Row {
            spacing: 4 * p.k
            Rectangle {
                width: 150 * p.k; height: 64 * p.k; radius: 14 * p.k; color: Qt.alpha(Skin.bg, .6); border { width: Math.max(1, 3 * p.k); color: p.ink }
                Rectangle { x: 8 * p.k; y: 8 * p.k; height: parent.height - 2 * y; width: (parent.width - 2 * x) * p.power / 100; radius: 7 * p.k; color: p.strength; opacity: .85 }
                Head { anchors.centerIn: parent; text: p.power; font.pixelSize: 32 * p.k; color: "#FFFFFF" }
            }
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 7 * p.k; height: 24 * p.k; radius: 3 * p.k; color: p.ink }
        }
    }
    Component { id: batBars; Row { id: bb; spacing: 8 * p.k; Repeater { model: 10; Rectangle { required property int index; width: 9 * p.k; height: 40 * p.k; radius: 2 * p.k; color: index * 10 < p.power ? p.strength : Qt.alpha(Skin.surface2, .8); transform: Matrix4x4 { matrix: Qt.matrix4x4(1, -.34, 0, 7 * p.k, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) } } } Head { leftPadding: 10 * p.k; text: p.power + "%"; font.pixelSize: 24 * p.k; anchors.verticalCenter: parent.verticalCenter } } }

    readonly property bool lost: facts.network === "Offline"
    readonly property string wire: facts.wired ? "nodes" : lost ? "wifi-off" : "wifi"
    Component { id: network; Loader { property bool there: !!p.facts.network; sourceComponent: ({ chip: netChip, dot: netDot, mark: netMark, words: netWords })[p.style] || netSmall } }
    Component { id: netSmall; Small { glyph: p.wire; says: p.facts.network || "Your network" } }
    Component { id: netChip; Chip { glyph: p.wire; says: p.facts.network || "Your network"; tone: p.lost ? Skin.line : p.ink } }
    Component { id: netDot; Row { spacing: 12 * p.k; Rectangle { width: 12 * p.k; height: width; radius: width / 2; color: p.lost ? Skin.line : Skin.success; anchors.verticalCenter: parent.verticalCenter } Head { text: p.facts.network || "Your network"; font.pixelSize: 20 * p.k; font.weight: Font.Medium } } }
    Component { id: netMark; Glyph { implicitWidth: 64 * p.k; implicitHeight: implicitWidth; name: p.wire; color: p.lost ? Skin.line : p.ink } }
    Component { id: netWords; Head { text: p.lost ? "Not connected" : (p.facts.wired ? "On the cable" : "On " + (p.facts.network || "your network")); font.pixelSize: 32 * p.k; font.weight: Font.Light } }

    readonly property bool lab: facts.mode === "lab"
    Component { id: status; Loader { sourceComponent: ({ chip: stChip, lamp: stLamp, line: stLine })[p.style] || stSmall } }
    Component { id: stChip; Chip { glyph: p.lab ? "flask" : "shield"; says: p.lab ? "Lab" : "Locked"; tone: p.lab ? Skin.warning : Skin.success } }
    Component { id: stLamp; Slash { width: 16 * p.k; height: 64 * p.k; color: p.lab ? Skin.warning : Skin.success } }
    Component { id: stLine; Head { text: (p.lab ? "Lab" : "Locked") + "  \u00b7  " + (p.facts.host || "sudosoc") + (p.facts.up ? "  \u00b7  up " + p.facts.up : ""); font.pixelSize: 20 * p.k; font.weight: Font.Medium } }
    Component {
        id: stSmall
        Column {
            spacing: 6 * p.k
            Row {
                spacing: 12 * p.k
                Slash { width: 7 * p.k; height: 20 * p.k; color: p.facts.mode === "lab" ? Skin.warning : Skin.success; anchors.verticalCenter: parent.verticalCenter }
                Head { text: p.facts.mode === "lab" ? "LAB" : "LOCKED"; font.pixelSize: 20 * p.k }
            }
            Body { text: (p.facts.host || "sudosoc") + (p.facts.up ? "   up " + p.facts.up : ""); color: Skin.muted; font.pixelSize: 16 * p.k }
        }
    }
    Component { id: words; Row { spacing: 20 * p.k; Slash { visible: p.style === "slash"; width: 7 * p.k; height: wt.implicitHeight * .8; anchors.verticalCenter: parent.verticalCenter } Head { id: wt; text: p.w.text || "Your words"; font.pixelSize: 32 * p.k; font.family: p.style === "mono" ? "JetBrains Mono" : p.style === "body" ? Skin.body : Skin.head; font.weight: p.style === "light" ? Font.Light : Font.DemiBold } } }
    Component { id: logo; Image { source: p.style === "word" ? "images/lockup.svg" : "images/mark.svg"; sourceSize.height: (p.style === "word" ? 44 : 120) * p.k } }
}
