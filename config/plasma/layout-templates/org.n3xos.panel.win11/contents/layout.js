var panel = new Panel;
panel.location = "bottom";
panel.height = 46;
panel.floating = false;
panel.hiding = "none";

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

panel.addWidget("org.kde.plasma.panelspacer");
panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");

panel.addWidget("org.kde.plasma.showdesktop");
