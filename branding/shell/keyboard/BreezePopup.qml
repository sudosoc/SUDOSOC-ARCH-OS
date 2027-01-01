import QtQuick

Rectangle {
    property BreezeConstants theme
    color: theme.popupBackgroundColor
    radius: theme.popupRadius
    border { width: 1; color: theme.popupBorderColor }
}
