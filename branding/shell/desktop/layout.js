// The SUDOSOC desktop: a status bar along the top, a dock at the bottom
// that gets out of the way, and nothing on the wallpaper.
var side = {
    launchers: ["applications:org.kde.dolphin.desktop", "preferred://browser", "applications:sudosoc-terminal.desktop",
                "applications:sudosoc-drawer.desktop", "applications:sudosoc-arsenal.desktop",
                "applications:org.kde.kate.desktop", "applications:sudosoc-settings.desktop"]
};

function safeAdd(panel, id) {
    var w = panel.addWidget(id);
    return w;
}

// At a first start this can run before Plasma has met its screens, and
// screenCount is then 0. One set of panels is made regardless: a desktop
// with no panel at all has no way to add one that a person would find.
// Plasma may also run this file twice in a row, so panels that are
// already here mean the work is done.
var known = screenCount > 0;
var wanted = panels().length > 0 ? 0 : Math.max(1, screenCount);
for (var s = 0; s < wanted; ++s) {
    var bar = new Panel;
    if (known) bar.screen = s;
    bar.location = "top";
    bar.height = 36;
    bar.floating = true;
    bar.hiding = "none";
    bar.alignment = "center";
    bar.lengthMode = "fill";

    var menu = safeAdd(bar, "com.sudosoc.launcher");
    menu.currentConfigGroup = ["Shortcuts"];
    menu.writeConfig("global", "Meta");
    safeAdd(bar, "com.sudosoc.running");
    safeAdd(bar, "org.kde.plasma.appmenu");
    safeAdd(bar, "org.kde.plasma.panelspacer");
    var clock = safeAdd(bar, "org.kde.plasma.digitalclock");
    clock.currentConfigGroup = ["Appearance"];
    clock.writeConfig("dateDisplayFormat", 1);          // date beside the time
    clock.writeConfig("dateFormat", "custom");
    clock.writeConfig("customDateFormat", "ddd d MMM");
    clock.writeConfig("autoFontAndSize", false);
    clock.writeConfig("fontFamily", "Chakra Petch");
    clock.writeConfig("fontSize", 11);
    clock.writeConfig("fontWeight", 600);
    safeAdd(bar, "org.kde.plasma.panelspacer");
    safeAdd(bar, "com.sudosoc.bar");
    safeAdd(bar, "org.kde.plasma.systemtray");      // sudosoc-bar takes out of it what the two after it do
    safeAdd(bar, "com.sudosoc.control");
    safeAdd(bar, "com.sudosoc.notes");

    if (s === 0) {
        var dock = new Panel;
        if (known) dock.screen = s;
        dock.location = "bottom";
        dock.height = 62;
        dock.lengthMode = "fit";
        dock.alignment = "center";
        dock.floating = true;
        dock.hiding = "dodgewindows";
        var drawer = safeAdd(dock, "com.sudosoc.drawer");
        drawer.currentConfigGroup = ["Shortcuts"];
        drawer.writeConfig("global", "Meta+A");
        drawer.currentConfigGroup = ["General"];
        drawer.writeConfig("among", true);       // its button is in the middle of the programs
        var tasks = safeAdd(dock, "org.kde.plasma.icontasks");
        tasks.currentConfigGroup = ["General"];
        tasks.writeConfig("launchers", side.launchers.join(","));
        tasks.writeConfig("fill", false);
        tasks.writeConfig("iconSpacing", 1);
        safeAdd(dock, "com.sudosoc.dockadd");
    }
}

var d = desktops();
for (var i = 0; i < d.length; ++i) {
    d[i].wallpaperPlugin = "org.kde.image";
    d[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d[i].writeConfig("Image", "file:///usr/share/wallpapers/SUDOSOC-blood-moon/");
}
