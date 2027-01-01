import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Controls.Basic as C
import org.kde.kirigami as Kirigami
import org.kde.layershell as LayerShell
import org.kde.notificationmanager as Nm
import "skin.js" as Skin

// What was just said, at the top right until its time is up. The pointer on one
// holds it. Files that are being copied stay while they are, with their way to
// be paused and stopped.
Window {
    id: win
    required property var set                // Nm.Settings of the centre
    required property bool quiet
    required property bool read              // the centre is open, and has them all
    property int most: 4
    // Counted by what is drawn: the count of the model itself is told one late.
    visible: rows.count > 0 && !read
    color: "transparent"; transientParent: null; flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    width: 404; height: Math.max(1, stack.implicitHeight)
    LayerShell.Window.scope: "notification"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorRight
    LayerShell.Window.margins.top: Skin.edge
    LayerShell.Window.margins.right: Skin.edge
    LayerShell.Window.exclusionZone: 0
    // It never takes the keyboard by itself: that closed the menu one had open, and
    // took the letters of whoever was writing. Only the pointer on one that can be
    // answered gives it the right to be clicked into.
    property bool asked: false
    LayerShell.Window.keyboardInteractivity: asked ? LayerShell.Window.KeyboardInteractivityOnDemand : LayerShell.Window.KeyboardInteractivityNone

    // What comes while one is left alone is marked as such, and is in the centre.
    Binding { target: Nm.Server; property: "inhibited"; value: win.quiet }
    Nm.Notifications {
        id: news
        limit: win.most
        showExpired: false; showDismissed: false; showAddedDuringInhibition: false
        showJobs: win.set.jobsInNotifications !== false
        sortMode: Nm.Notifications.SortByTypeAndUrgency; sortOrder: Qt.AscendingOrder; groupMode: Nm.Notifications.GroupDisabled
        blacklistedDesktopEntries: win.set.popupBlacklistedApplications; blacklistedNotifyRcNames: win.set.popupBlacklistedServices
        whitelistedDesktopEntries: win.quiet ? win.set.doNotDisturbPopupWhitelistedApplications : []
        whitelistedNotifyRcNames: win.quiet ? win.set.doNotDisturbPopupWhitelistedServices : []
        urgencies: (!win.quiet || win.set.criticalPopupsInDoNotDisturbMode ? Nm.Notifications.CriticalUrgency : 0) | (win.quiet ? 0 : Nm.Notifications.NormalUrgency) | (!win.quiet && win.set.lowPriorityPopups ? Nm.Notifications.LowUrgency : 0)
    }
    Column {
        id: stack
        width: parent.width; spacing: 8
        move: Transition { NumberAnimation { property: "y"; duration: Skin.quick; easing.type: Easing.OutCubic } }
        Repeater {
            id: rows
            model: news
            delegate: Item {
                id: one
                required property var model
                required property int index
                readonly property bool job: model.type === Nm.Notifications.JobType
                readonly property bool works: job && model.jobState !== Nm.Notifications.JobStateStopped
                readonly property bool urgent: model.urgency === Nm.Notifications.CriticalUrgency
                readonly property int time: works || urgent && !model.timeout ? 0 : model.timeout === 0 ? 0 : model.timeout > 0 ? model.timeout : win.set.popupTimeout + (model.urls && model.urls.length ? 5000 : 0)
                property real rest: 1
                property bool gone: false
                function at() { return news.index(index, 0) }
                function away() { if (!gone) { gone = true; news.expire(at()) } }
                width: stack.width; height: body.implicitHeight + 26
                Component.onCompleted: { news.stopTimeout(at()); news.playSoundHint(at()); come.start() }
                ParallelAnimation {
                    id: come
                    NumberAnimation { target: card; property: "x"; from: 60; to: 0; duration: Skin.calm; easing.type: Easing.OutCubic }
                    NumberAnimation { target: card; property: "opacity"; from: 0; to: 1; duration: Skin.quick }
                }
                NumberAnimation {
                    id: wait
                    target: one; property: "rest"; from: 1; to: 0; duration: Math.max(1, one.time)
                    running: one.time > 0; paused: running && (hit.containsMouse || hold.hovered || answer.activeFocus)
                    onFinished: one.away()
                }
                // New words in the same one begin its time again.
                readonly property string said: (model.summary || "") + (model.body || "")
                onSaidChanged: if (wait.running) wait.restart()

                Plate {
                    id: card
                    width: parent.width; height: parent.height; size: "window"; fill: Qt.alpha(Skin.surface, .97); line: one.urgent ? Skin.error : Skin.border
                    HoverHandler { id: hold }
                    MouseArea {
                        id: hit
                        anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        cursorShape: one.model.hasDefaultAction || one.urls.length ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: e => {
                            if (e.button === Qt.MiddleButton) news.close(one.at());
                            else if (one.model.hasDefaultAction) news.invokeDefaultAction(one.at(), one.model.resident ? Nm.Notifications.None : Nm.Notifications.Close);
                            else if (one.urls.length === 1 && !one.works) { Qt.openUrlExternally(one.urls[0]); news.close(one.at()) }
                            else if (!one.works) one.away();
                        }
                    }
                    // how long it stays, and how far a job is
                    Rectangle { x: Skin.rw; anchors.bottom: parent.bottom; anchors.bottomMargin: 4; height: 3; radius: 1.5; width: (parent.width - 2 * Skin.rw) * (one.works ? Math.max(0, one.model.percentage || 0) / 100 : one.time ? one.rest : 0); color: one.works ? Skin.accent : Skin.border }
                    ColumnLayout {
                        id: body
                        anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: 16; rightMargin: 12; topMargin: 12 }
                        spacing: 4
                        RowLayout {
                            spacing: 8
                            Kirigami.Icon { source: one.model.applicationIconName || (typeof one.model.iconName === "string" && one.model.iconName) || "sudosoc-glyph-bell"; implicitWidth: 18; implicitHeight: 18 }
                            Text { Layout.fillWidth: true; text: (one.model.applicationName || "SUDOSOC") + (one.model.originName ? "  /  " + one.model.originName : ""); textFormat: Text.PlainText; elide: Text.ElideRight; color: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.small }
                            Text { visible: one.works; text: (one.model.percentage || 0) + " %"; color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.small }
                            Key { visible: one.works && one.model.suspendable; glyph: one.model.jobState === Nm.Notifications.JobStateSuspended ? "play" : "pause"; says: one.model.jobState === Nm.Notifications.JobStateSuspended ? "Go on" : "Pause"; onClicked: one.model.jobState === Nm.Notifications.JobStateSuspended ? news.resumeJob(one.at()) : news.suspendJob(one.at()) }
                            Key { visible: one.works; glyph: "up"; says: "Out of the way, into the centre"; onClicked: one.model.dismissed = true }
                            Key { glyph: one.works && one.model.killable ? "stop" : "cancel"; says: one.works && one.model.killable ? "Stop it" : "Clear"; onClicked: one.works && one.model.killable ? news.killJob(one.at()) : news.close(one.at()) }
                        }
                        RowLayout {
                            spacing: 12
                            Kirigami.Icon { readonly property var pic: one.model.image; visible: valid && !!pic; source: pic; implicitWidth: 48; implicitHeight: 48; Layout.alignment: Qt.AlignTop }
                            ColumnLayout {
                                spacing: 2
                                Text { Layout.fillWidth: true; visible: text !== ""; text: one.model.summary || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.word; font.weight: Font.Medium }
                                Text {
                                    Layout.fillWidth: true; visible: text !== ""; wrapMode: Text.Wrap; maximumLineCount: 5; elide: Text.ElideRight; textFormat: Text.PlainText
                                    color: Skin.text; opacity: .85; font.family: Skin.body; font.pixelSize: Skin.small
                                    text: one.plain(one.model.body || one.model.jobError && String(one.model.jobDetails && one.model.jobDetails.text || "") || (one.works && one.model.jobDetails ? one.model.jobDetails.text : ""))
                                }
                            }
                        }
                        RowLayout {
                            HoverHandler { onHoveredChanged: if (hovered) win.asked = true; else if (!answer.activeFocus) win.asked = false }
                            Component.onDestruction: win.asked = false
                            visible: one.model.hasReplyAction === true; Layout.topMargin: 4; spacing: 6
                            C.TextField {
                                id: answer
                                Layout.fillWidth: true; implicitWidth: 120; implicitHeight: 32; color: Skin.text; placeholderText: one.model.replyPlaceholderText || "Answer"; placeholderTextColor: Skin.muted; font.family: Skin.body; font.pixelSize: Skin.small
                                background: Plate { size: "button"; fill: Skin.bg; line: answer.activeFocus ? Skin.line : Skin.border }
                                onAccepted: if (text) news.reply(one.at(), text, Nm.Notifications.Close)
                            }
                            Act { text: one.model.replySubmitButtonText || "Send"; onClicked: answer.accepted() }
                        }
                        Flow {
                            Layout.fillWidth: true; Layout.topMargin: 4; spacing: 6; visible: acts.count > 0
                            Repeater { id: acts; model: one.model.actionNames || []; Act { required property string modelData; required property int index; text: (one.model.actionLabels || [])[index] || modelData; onClicked: news.invokeAction(one.at(), modelData, one.model.resident ? Nm.Notifications.None : Nm.Notifications.Close) } }
                        }
                    }
                }
                readonly property var urls: Array.from(model.urls || [])
                // Their words, and nothing that a program could draw with them.
                function plain(t) { return String(t || "").replace(/<br\s*\/?>/gi, "\n").replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&amp;/g, "&").trim() }
            }
        }
    }
    component Key: MouseArea {
        id: ky
        property string glyph
        property string says
        implicitWidth: 24; implicitHeight: 24; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.Button; Accessible.name: says
        Rectangle { anchors.fill: parent; radius: Skin.rb; color: Skin.near; opacity: ky.containsMouse ? 1 : 0 }
        Glyph { anchors.centerIn: parent; width: 13; height: 13; name: ky.glyph; color: ky.containsMouse ? Skin.text : Skin.muted }
        Hint { text: ky.says; visible: ky.containsMouse }
    }
    component Act: MouseArea {
        id: ac
        property string text
        implicitWidth: lb.implicitWidth + 26; implicitHeight: 30; width: implicitWidth; height: implicitHeight; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.Button; Accessible.name: text
        Plate { anchors.fill: parent; size: "button"; fill: ac.containsMouse ? Skin.near : Skin.surface2; line: ac.containsMouse ? Skin.rim : Skin.border }
        Text { id: lb; anchors.centerIn: parent; text: ac.text; textFormat: Text.PlainText; color: Skin.text; font.family: Skin.head; font.pixelSize: Skin.small }
    }
}
