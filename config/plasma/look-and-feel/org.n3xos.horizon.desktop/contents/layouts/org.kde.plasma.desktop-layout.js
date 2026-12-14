// N3xOS Horizon Default Desktop & Windows 11 Centered Taskbar Layout
var allDesktops = desktops();
for (var i = 0; i < allDesktops.length; i++) {
    var d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/N3xOSHorizon/");
}

var panel = new Panel;
panel.location = "bottom";
panel.height = 46;
panel.floating = false;
panel.hiding = "none";

// Left flexible spacer centers the Start button and pinned icons like Windows 11
panel.addWidget("org.kde.plasma.panelspacer");

var kickoff = panel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["Shortcuts"];
kickoff.writeConfig("global", "Alt+F1");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "/usr/share/pixmaps/n3xos-start.svg");
kickoff.writeConfig("menuLabel", "");
kickoff.writeConfig("favoritesPortedToKAstats", "true");
kickoff.writeConfig("favorites", [
    "firefox.desktop",
    "org.kde.dolphin.desktop",
    "org.kde.discover.desktop",
    "n3xos-welcome.desktop",
    "libreoffice-writer.desktop",
    "vlc.desktop",
    "systemsettings.desktop",
    "org.kde.konsole.desktop"
]);
kickoff.writeConfig("systemFavorites", [
    "suspend",
    "hibernate",
    "reboot",
    "shutdown"
]);

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:firefox.desktop",
    "applications:org.kde.discover.desktop",
    "applications:n3xos-welcome.desktop",
    "applications:systemsettings.desktop"
]);
tasks.writeConfig("groupingStrategy", "1");

// Right flexible spacer pushes system tray, clock, and show-desktop to the bottom-right corner
panel.addWidget("org.kde.plasma.panelspacer");

panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");

panel.addWidget("org.kde.plasma.showdesktop");
