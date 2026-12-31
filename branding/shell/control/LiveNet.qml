import org.kde.plasma.networkmanagement as Nm

// The picture of the network, as Plasma keeps it. Alone in its file, so that a
// Plasma that moves it costs the picture and not the panel.
Nm.ConnectionIcon { readonly property string picture: connectionIcon }
