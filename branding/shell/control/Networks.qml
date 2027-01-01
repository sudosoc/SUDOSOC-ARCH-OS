import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.plasma.networkmanagement as Nm
import "skin.js" as Skin

// Every way this machine has to a network, as it stands this moment: the cable
// and the networks in the air, in one list. One click connects or asks for the
// password in its place; another opens what there is to know about it.
// Plasma keeps the list, so nothing here is asked for or waited for.
ColumnLayout {
    id: net
    signal settings()
    property string open: ""                 // the one that shows more
    property string failed: ""
    property string why: ""
    property string trying: ""
    spacing: 8

    Nm.Handler {
        id: hand
        onConnectionActivationFailed: (path, message) => { net.failed = path; net.why = message || "It did not connect."; net.trying = "" }
    }
    Nm.EnabledConnections { id: may }
    Nm.AvailableDevices { id: has }
    Nm.NetworkModel { id: all }
    Nm.AppletProxyModel { id: sorted; sourceModel: all }
    Timer { interval: 15000; repeat: true; running: net.visible && may.wirelessEnabled; triggeredOnStart: true; onTriggered: hand.requestScan() }

    component Words: Text { color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.word; font.weight: Font.Medium; textFormat: Text.PlainText; elide: Text.ElideRight }
    component Small: Words { color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.small; font.weight: Font.Normal }
    // Four bars, and as many of them lit as there is signal.
    component Bars: Row {
        property int level: 0
        property color ink: Skin.text
        spacing: 2; height: 16
        Repeater {
            model: 4
            Rectangle { required property int index; width: 3; height: 5 + index * 3.5; radius: 1.5; anchors.bottom: parent.bottom; color: parent.ink; opacity: parent.level > index * 25 + (index ? 0 : -1) ? 1 : .28 }
        }
    }
    component Flip: MouseArea {
        property bool on: false
        width: 40; height: 22; cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.CheckBox; Accessible.checked: on
        Rectangle { anchors.fill: parent; radius: height / 2; color: parent.on ? Skin.accent : Skin.surface2; border { width: 1; color: parent.on ? Skin.line : Skin.border } Behavior on color { ColorAnimation { duration: Skin.quick } } }
        Rectangle { y: 4; x: parent.on ? parent.width - 18 : 4; width: 14; height: 14; radius: 7; color: parent.on ? "#FFFFFF" : Skin.muted; Behavior on x { NumberAnimation { duration: Skin.quick; easing.type: Easing.OutCubic } } }
    }

    RowLayout {
        visible: has.wirelessDeviceAvailable
        Layout.fillWidth: true; spacing: 10
        Words { text: "Wi-Fi"; Layout.fillWidth: true }
        Small { text: !may.wirelessHwEnabled ? "Switched off on the machine itself" : may.wirelessEnabled ? (hand.scanning ? "Looking..." : "") : "Off" }
        Flip { Accessible.name: "Wi-Fi"; on: may.wirelessEnabled; enabled: may.wirelessHwEnabled; onClicked: hand.enableWireless(!may.wirelessEnabled) }
    }

    ListView {
        id: list
        Layout.fillWidth: true; Layout.preferredHeight: Math.min(400, contentHeight)
        clip: true; spacing: 0; boundsBehavior: Flickable.StopAtBounds
        model: sorted
        C.ScrollBar.vertical: C.ScrollBar { policy: list.contentHeight > list.height ? C.ScrollBar.AlwaysOn : C.ScrollBar.AlwaysOff; width: 6 }
        delegate: Item {
            id: it
            required property int index
            required property var model
            readonly property bool wired: model.Type === Nm.Enums.Wired
            readonly property bool air: model.Type === Nm.Enums.Wireless
            readonly property bool on: model.ConnectionState === Nm.Enums.Activated
            readonly property bool going: model.ConnectionState === Nm.Enums.Activating
            readonly property bool known: !!model.Uuid
            readonly property bool secret: !known && air && [Nm.Enums.StaticWep, Nm.Enums.WpaPsk, Nm.Enums.Wpa2Psk, Nm.Enums.SAE].includes(model.SecurityType)
            readonly property bool locked: air && model.SecurityType !== Nm.Enums.NoneSecurity && model.SecurityType !== Nm.Enums.UnknownSecurity
            readonly property string me: model.ItemUniqueName + model.DevicePath
            readonly property bool more: net.open === me
            readonly property bool fits: (wired || air || model.Type === Nm.Enums.Bluetooth || model.Type === Nm.Enums.Gsm) && model.DevicePath !== ""
            readonly property bool bad: net.failed !== "" && net.failed === model.ConnectionPath
            visible: fits
            width: list.width - (list.contentHeight > list.height ? 10 : 0); height: fits ? row.height + 4 : 0
            function go() {
                net.failed = ""; net.trying = me;
                if (on || going) hand.deactivateConnection(model.ConnectionPath, model.DevicePath);
                else if (known) hand.activateConnection(model.ConnectionPath, model.DevicePath, model.SpecificPath);
                else if (secret) hand.addAndActivateConnection(model.DevicePath, model.SpecificPath, key.text);
                else hand.addAndActivateConnection(model.DevicePath, model.SpecificPath);
                key.text = "";
                net.open = "";
            }
            Rectangle {
                id: row
                width: parent.width; height: body.implicitHeight + 16; radius: Skin.rb
                color: it.on ? Skin.sel : area.containsMouse || it.more ? Skin.near : "transparent"
                border { width: it.on ? 1 : 0; color: Skin.line }
                Behavior on color { ColorAnimation { duration: Skin.quick } }
                MouseArea {
                    id: area
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    Accessible.role: Accessible.Button; Accessible.name: it.model.ItemUniqueName + ", " + state_.text
                    // What is connected, or wants a password, opens. The rest connects.
                    onClicked: if (it.more) net.open = ""; else if (it.on || it.secret) { net.open = it.me; if (it.secret) key.forceActiveFocus() } else it.go()
                }
                ColumnLayout {
                    id: body
                    anchors { left: parent.left; right: parent.right; leftMargin: 12; rightMargin: 12; top: parent.top; topMargin: 8 }
                    spacing: 8
                    RowLayout {
                        Layout.fillWidth: true; spacing: 12
                        Item {
                            implicitWidth: 20; implicitHeight: 20
                            Bars { visible: it.air; anchors.centerIn: parent; level: it.model.Signal || 0; ink: it.on ? Skin.seltext : Skin.text }
                            Glyph { visible: !it.air; anchors.fill: parent; name: it.wired ? "nodes" : "bluetooth"; color: it.on ? Skin.seltext : Skin.text; hot: it.on ? color : Skin.line }
                        }
                        ColumnLayout {
                            spacing: 0; Layout.fillWidth: true
                            Words { Layout.fillWidth: true; text: it.wired && /^Wired connection/.test(it.model.ItemUniqueName) ? "Cable" + (/ 1$/.test(it.model.ItemUniqueName) ? "" : it.model.ItemUniqueName.replace("Wired connection", "")) : it.model.ItemUniqueName; color: it.on ? Skin.seltext : Skin.text }
                            Small {
                                id: state_
                                Layout.fillWidth: true
                                visible: text !== ""
                                color: it.bad ? Skin.error : it.on ? Qt.alpha(Skin.seltext, .75) : Skin.muted
                                text: it.bad ? net.why : it.on ? "Connected" : it.going ? "Connecting..." : it.known ? (it.wired ? "Not connected" : "Known") : ""
                            }
                        }
                        Glyph { visible: it.locked && !it.on; implicitWidth: 14; implicitHeight: 14; name: "lock"; color: Skin.muted }
                    }
                    RowLayout {
                        visible: it.more && it.secret; Layout.fillWidth: true; spacing: 8
                        C.TextField {
                            id: key
                            Layout.fillWidth: true; implicitHeight: 36
                            placeholderText: "Password"; echoMode: eye.on ? TextInput.Normal : TextInput.Password
                            color: Skin.text; placeholderTextColor: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.word; leftPadding: 12
                            background: Rectangle { radius: Skin.rb; color: Skin.surface; border { width: 1; color: key.activeFocus ? Skin.line : Skin.border } }
                            onAccepted: if (join.enabled) it.go()
                        }
                        Push { id: eye; glyph: on ? "eye-off" : "eye"; label: on ? "Hide" : "Show"; onClicked: on = !on }
                        Push { id: join; text: "Connect"; primary: true; enabled: key.text.length >= (it.model.SecurityType === Nm.Enums.StaticWep ? 5 : 8); onClicked: it.go() }
                    }
                    GridLayout {
                        visible: it.more && it.on; Layout.fillWidth: true; columns: 2; columnSpacing: 14; rowSpacing: 3
                        // Address, speed, channel and the like, as the system words them.
                        Repeater {
                            model: it.more && it.on && it.model.ConnectionDetailsModel ? it.model.ConnectionDetailsModel : null
                            RowLayout {
                                required property var model
                                visible: !model.isSection && !!model.detailValue
                                Layout.columnSpan: 2; Layout.fillWidth: true; spacing: 12
                                Small { text: parent.model.detailLabel || ""; color: Qt.alpha(Skin.seltext, .7); Layout.preferredWidth: 130 }
                                Small { text: parent.model.detailValue || ""; color: Skin.seltext; Layout.fillWidth: true }
                            }
                        }
                    }
                    RowLayout {
                        visible: it.more && it.on; spacing: 8
                        Push { text: "Disconnect"; onClicked: it.go() }
                        Push { text: "Forget"; visible: it.air; onClicked: { net.open = ""; hand.removeConnection(it.model.ConnectionPath) } }
                    }
                }
            }
        }
    }
    // What is missing has a reason, and the reason is said.
    Small {
        Layout.fillWidth: true; wrapMode: Text.Wrap; elide: Text.ElideNone
        visible: text !== ""
        text: !has.wiredDeviceAvailable && !has.wirelessDeviceAvailable ? "No network card is seen. Fix a problem can look for the reason."
            : has.wirelessDeviceAvailable && may.wirelessEnabled && list.count === 0 ? "No network in reach yet."
            : has.wiredDeviceAvailable && !has.wirelessDeviceAvailable && list.count === 0 ? "No cable is plugged in, and this machine has no Wi-Fi card that the system knows." : ""
    }
    RowLayout {
        Layout.fillWidth: true; spacing: 8
        Push { text: "Network settings"; glyph: "gear"; onClicked: net.settings() }
        Item { Layout.fillWidth: true }
        Push { visible: has.wirelessDeviceAvailable && may.wirelessEnabled; glyph: "restart"; label: "Look again"; onClicked: hand.requestScan() }
    }
}
