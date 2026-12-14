import QtQuick
import calamares.slideshow

Presentation {
    id: presentation

    function nextSlide() {
        presentation.goToNextSlide();
    }

    Timer {
        id: advanceTimer
        interval: 8000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.nextSlide()
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#0B1220" }
                GradientStop { position: 1.0; color: "#13294B" }
            }

            Column {
                anchors.centerIn: parent
                spacing: 18
                width: parent.width * 0.8

                Image {
                    source: "calamares-logo.png"
                    width: 112
                    height: 112
                    fillMode: Image.PreserveAspectFit
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "Welcome to N3xOS 1.0 (Horizon)"
                    color: "#FFFFFF"
                    font.pixelSize: 28
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }

                Text {
                    text: "A friendly, Windows-familiar desktop built on Ubuntu 26.04 LTS.\nNo forced telemetry, no terminal required, just your PC working your way."
                    color: "#CBD5E1"
                    font.pixelSize: 16
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#0B1220" }
                GradientStop { position: 1.0; color: "#0C4A6E" }
            }

            Column {
                anchors.centerIn: parent
                spacing: 16
                width: parent.width * 0.78

                Text {
                    text: "Feel Right at Home"
                    color: "#38BDF8"
                    font.pixelSize: 26
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }

                Text {
                    text: "Centered taskbar, familiar Start menu, double-click files, Aero Snap tiling, and Windows keyboard shortcuts (Win+E, Win+L, Win+Shift+S, Ctrl+Shift+Esc) work out of the box."
                    color: "#E2E8F0"
                    font.pixelSize: 16
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#0B1220" }
                GradientStop { position: 1.0; color: "#1E1B4B" }
            }

            Column {
                anchors.centerIn: parent
                spacing: 16
                width: parent.width * 0.78

                Text {
                    text: "Apps & Gaming Ready"
                    color: "#818CF8"
                    font.pixelSize: 26
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }

                Text {
                    text: "Install thousands of apps graphically from Discover & Flathub, browse with native Firefox, edit documents with LibreOffice, and run Windows apps or games with Wine, Steam, and Lutris."
                    color: "#E2E8F0"
                    font.pixelSize: 16
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#0B1220" }
                GradientStop { position: 1.0; color: "#064E3B" }
            }

            Column {
                anchors.centerIn: parent
                spacing: 16
                width: parent.width * 0.78

                Text {
                    text: "Safe, Fast & Backed Up"
                    color: "#34D399"
                    font.pixelSize: 26
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }

                Text {
                    text: "Powered by Ubuntu 26.04 LTS security updates through 2031, UFW firewall protection, compressed zram memory, and Timeshift system restore points."
                    color: "#E2E8F0"
                    font.pixelSize: 16
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }
}
