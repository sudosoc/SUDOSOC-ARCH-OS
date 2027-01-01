pragma Singleton
import QtQuick
import "skin.js" as Skin

// The on-screen keyboard of the desktop is Plasma's: it knows every layout and
// writes into any program. Its looks come from a module of three files, and these
// are ours in its place, so that it is the keyboard of the lock screen. The names
// are Plasma's, because its own style asks for them.
QtObject {
    property real scaleHint
    readonly property string fontFamily: Skin.body
    readonly property real keyBackgroundMargin: Math.round(8 * scaleHint)
    readonly property real keyContentMargin: Math.round(40 * scaleHint)
    readonly property real keyIconScale: scaleHint * .7

    property color primaryColor: Skin.bg
    property color primaryLightColor: Skin.surface2
    property color primaryDarkColor: Skin.near
    property color textOnPrimaryColor: Skin.text
    property color secondaryColor: Skin.surface
    property color secondaryLightColor: Skin.surface2
    property color secondaryDarkColor: Skin.bg
    property color textOnSecondaryColor: Skin.text

    property color keyboardBackgroundColor: Qt.alpha(Skin.bg, .74)
    property color normalKeyBackgroundColor: Qt.alpha(Skin.surface2, .62)
    property color normalKeyPressedBackgroundColor: Skin.accent
    property color highlightedKeyBackgroundColor: Qt.alpha(Skin.surface, .5)
    property color capsLockKeyAccentColor: Skin.line
    property color modeKeyAccentColor: Skin.line
    property color keyTextColor: Skin.text
    property color keySmallTextColor: Skin.muted
    property color popupBackgroundColor: Skin.surface
    property color popupBorderColor: Skin.rim
    property color popupTextColor: Skin.text
    property color popupTextSelectedColor: Skin.seltext
    property color popupHighlightBorderColor: Skin.line
    property color popupHighlightColor: Skin.sel
    property color selectionListTextColor: Skin.text
    property color selectionListSeparatorColor: Skin.border
    property color selectionListBackgroundColor: Skin.bg
    property color navigationHighlightColor: Skin.near
    property color navigationHighlightBorderColor: Skin.line

    readonly property real buttonRadius: Math.round(28 * scaleHint)
    readonly property real popupRadius: Skin.rc
}
