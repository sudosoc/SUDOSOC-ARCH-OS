import QtQuick
import org.kde.plasma.private.volume as Pa

Item {
    readonly property var sink: Pa.PreferredDevice.sink
    readonly property bool there: !!sink
    readonly property int level: sink ? Math.round(sink.volume / Pa.PulseAudio.NormalVolume * 100) : 0
    readonly property bool muted: sink ? sink.muted : false
    function to(n) { if (sink) { sink.volume = Math.round(Math.max(0, Math.min(100, n)) / 100 * Pa.PulseAudio.NormalVolume); if (n > 0) sink.muted = false } }
    function mute() { if (sink) sink.muted = !sink.muted }
}
