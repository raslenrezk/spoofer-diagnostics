import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: window
    width: 1480
    height: 920
    minimumWidth: 1024
    minimumHeight: 680
    visible: true
    title: "Spoofer Diagnostics"
    color: "#0b1018"

    property int currentPage: 0
    property string hardwareCategory: "processor"
    property string pageTitle: ["Overview", "Hardware inventory", "Diagnostics", "Reports & history", "About"][currentPage]


    component Surface: Rectangle {
        color: "#111a27"
        radius: 16
        border.width: 1
        border.color: "#202d3d"
    }

    component NavButton: Button {
        id: nav
        property bool active: false
        property string glyph: "•"
        implicitHeight: 48
        implicitWidth: 218
        leftPadding: 14
        rightPadding: 12
        background: Rectangle {
            radius: 10
            color: nav.active ? "#1b2c43" : (nav.hovered ? "#141f2e" : "transparent")
            border.width: nav.active ? 1 : 0
            border.color: "#29486b"
        }
        contentItem: Row {
            spacing: 13
            Text {
                text: nav.glyph
                color: nav.active ? "#76a9ff" : "#788ba3"
                font.pixelSize: 17
                width: 22
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: nav.text
                color: nav.active ? "#f1f6ff" : "#9baabe"
                font.pixelSize: 13
                font.weight: nav.active ? Font.DemiBold : Font.Medium
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    component MetricCard: Surface {
        property string label: ""
        property string value: "—"
        property string meta: ""
        property string symbol: "◈"
        Layout.fillWidth: true
        Layout.preferredHeight: 142
        Column {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 10
            Row {
                width: parent.width
                Text { text: label; color: "#8395ab"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.2 }
                Item { width: 1; height: 1 }
                Text { text: symbol; color: "#72a7ff"; font.pixelSize: 16 }
            }
            Text {
                width: parent.width
                text: value
                color: "#f1f5fb"
                font.pixelSize: 17
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
            Text { text: meta; color: "#8294aa"; font.pixelSize: 11; elide: Text.ElideRight; width: parent.width }
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.preferredWidth: 254
            Layout.fillHeight: true
            color: "#0d141f"
            border.width: 0
            ColumnLayout {
                anchors.fill: parent
                anchors.leftMargin: 18
                anchors.rightMargin: 18
                anchors.topMargin: 24
                anchors.bottomMargin: 18
                spacing: 0

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 11
                    Rectangle {
                        width: 38; height: 38; radius: 11
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: "#367fe8" }
                            GradientStop { position: 1.0; color: "#2354a2" }
                        }
                        Text { anchors.centerIn: parent; text: "S"; color: "white"; font.pixelSize: 20; font.weight: Font.Bold }
                    }
                    ColumnLayout {
                        spacing: 2
                        Text { text: "SPOOFER"; color: "#f1f5fb"; font.pixelSize: 13; font.weight: Font.Bold; font.letterSpacing: 1.3 }
                        Text { text: "DIAGNOSTICS"; color: "#7d91aa"; font.pixelSize: 9; font.weight: Font.DemiBold; font.letterSpacing: 1.6 }
                    }
                }

                Rectangle { Layout.fillWidth: true; Layout.topMargin: 24; Layout.bottomMargin: 22; height: 1; color: "#1d2938" }

                Text { text: "WORKSPACE"; color: "#8294aa"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.4; Layout.leftMargin: 9; Layout.bottomMargin: 10 }
                NavButton { text: "Overview"; glyph: "⌂"; active: currentPage === 0; onClicked: currentPage = 0 }
                NavButton { text: "Hardware"; glyph: "▦"; active: currentPage === 1; onClicked: currentPage = 1 }
                NavButton { text: "Diagnostics"; glyph: "⌁"; active: currentPage === 2; onClicked: currentPage = 2 }
                NavButton { text: "Reports & history"; glyph: "◷"; active: currentPage === 3; onClicked: currentPage = 3 }

                Item { Layout.fillHeight: true }
                Surface {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 102
                    color: "#111d2b"
                    Column {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 8
                        Row {
                            spacing: 7
                            Rectangle { width: 7; height: 7; radius: 4; color: diagnostics.busy ? "#e7b45b" : "#45c995"; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: diagnostics.busy ? "SCAN IN PROGRESS" : "SYSTEM MONITOR"; color: "#a9bbd0"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1 }
                        }
                        Text { text: diagnostics.busy ? "Collecting device data…" : "Read-only protection"; color: "#e5edf7"; font.pixelSize: 12; font.weight: Font.DemiBold }
                        Text { text: "No unique hardware IDs collected"; color: "#8294aa"; font.pixelSize: 9 }
                    }
                }
                NavButton { Layout.topMargin: 14; text: "About"; glyph: "ⓘ"; active: currentPage === 4; onClicked: currentPage = 4 }
                Text { text: "VERSION " + diagnostics.version; color: "#8294aa"; font.pixelSize: 9; Layout.leftMargin: 9; Layout.topMargin: 12 }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: "#0b1018"
            ColumnLayout {
                anchors.fill: parent
                spacing: 0
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 76
                    color: "#0b1018"
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 34
                        anchors.rightMargin: 34
                        Text { text: pageTitle; color: "#f1f5fb"; font.pixelSize: 20; font.weight: Font.DemiBold }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            radius: 9; color: "#121d2a"; border.color: "#253448"; border.width: 1
                            Layout.preferredWidth: 260; Layout.preferredHeight: 36
                            Row {
                                anchors.centerIn: parent; spacing: 8
                                Rectangle { width: 7; height: 7; radius: 4; color: "#45c995"; anchors.verticalCenter: parent.verticalCenter }
                                Text { text: diagnostics.status; color: "#a6b5c8"; font.pixelSize: 10; elide: Text.ElideRight; width: 218 }
                            }
                        }
                        Button {
                            text: diagnostics.busy ? "Scanning…" : "Run scan"
                            enabled: !diagnostics.busy
                            onClicked: diagnostics.startScan()
                            contentItem: Text { text: parent.text; color: "#ffffff"; font.pixelSize: 12; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                            background: Rectangle { radius: 9; color: parent.enabled ? (parent.hovered ? "#5596ff" : "#347be8") : "#26374c" }
                            implicitWidth: 116; implicitHeight: 38
                        }
                    }
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: "#1b2735" }

                StackLayout {
                    id: pages
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    currentIndex: currentPage

                    // OVERVIEW
                    Flickable {
                        clip: true
                        contentHeight: overviewColumn.implicitHeight + 64
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                        ColumnLayout {
                            id: overviewColumn
                            width: parent.width - 68
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.topMargin: 30
                            spacing: 22
                            Item { Layout.preferredHeight: 2 }
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    spacing: 5
                                    Text { text: "Your system, at a glance."; color: "#f0f5fc"; font.pixelSize: 25; font.weight: Font.DemiBold }
                                    Text { text: diagnostics.summaryText; color: "#8294aa"; font.pixelSize: 12 }
                                }
                                Item { Layout.fillWidth: true }
                                Text { text: "LIVE INVENTORY"; color: "#6d86a3"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.5 }
                            }
                            Surface {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 150
                                gradient: Gradient {
                                    GradientStop { position: 0.0; color: "#172b45" }
                                    GradientStop { position: 1.0; color: "#122033" }
                                }
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.margins: 24
                                    ColumnLayout {
                                        spacing: 8
                                        Text { text: "SYSTEM HEALTH OVERVIEW"; color: "#83b4ff"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.5 }
                                        Text { text: diagnostics.busy ? "Analyzing your hardware…" : "Know what’s inside your machine."; color: "#f3f7fc"; font.pixelSize: 21; font.weight: Font.DemiBold }
                                        Text { text: "Evidence-based checks. Transparent collection status. Privacy-first by design."; color: "#a1b4cc"; font.pixelSize: 11 }
                                    }
                                    Item { Layout.fillWidth: true }
                                    Rectangle {
                                        width: 78; height: 78; radius: 22
                                        color: "#213d60"; border.color: "#345b88"; border.width: 1
                                        Text { anchors.centerIn: parent; text: "⌁"; color: "#8fc0ff"; font.pixelSize: 38 }
                                    }
                                }
                            }
                            GridLayout {
                                Layout.fillWidth: true
                                columns: width > 900 ? 4 : 2
                                columnSpacing: 14; rowSpacing: 14
                                Repeater {
                                    model: diagnostics.summaryCards
                                    delegate: MetricCard {
                                        required property var modelData
                                        label: modelData.label
                                        value: modelData.value
                                        meta: modelData.meta
                                        symbol: "◈"
                                    }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 16
                                Surface {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 2
                                    Layout.preferredHeight: 275
                                    ColumnLayout {
                                        anchors.fill: parent; anchors.margins: 20; spacing: 13
                                        RowLayout {
                                            Text { text: "Recent diagnostic checks"; color: "#e9f0f9"; font.pixelSize: 14; font.weight: Font.DemiBold }
                                            Item { Layout.fillWidth: true }
                                            Button { text: "View all"; flat: true; onClicked: currentPage = 2 }
                                        }
                                        Repeater {
                                            model: diagnostics.diagnosticRows.slice(0, 4)
                                            delegate: RowLayout {
                                                required property var modelData
                                                Layout.fillWidth: true
                                                Rectangle { width: 7; height: 7; radius: 4; color: modelData.status === "OK" ? "#45c995" : modelData.status === "WARNING" ? "#e8b65c" : "#6e9de1" }
                                                ColumnLayout {
                                                    Layout.fillWidth: true; spacing: 3
                                                    Text { text: modelData.name; color: "#dce6f2"; font.pixelSize: 11; font.weight: Font.Medium }
                                                    Text { text: modelData.detail; color: "#778ba2"; font.pixelSize: 9; elide: Text.ElideRight; Layout.fillWidth: true }
                                                }
                                                Text { text: modelData.status; color: modelData.status === "WARNING" ? "#e8b65c" : "#8198b5"; font.pixelSize: 9; font.weight: Font.Bold }
                                            }
                                        }
                                        Item { Layout.fillHeight: true }
                                    }
                                }
                                Surface {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    Layout.preferredHeight: 275
                                    ColumnLayout {
                                        anchors.fill: parent; anchors.margins: 20; spacing: 12
                                        Text { text: "Collection transparency"; color: "#e9f0f9"; font.pixelSize: 14; font.weight: Font.DemiBold }
                                        Text { text: "The app reports only information Windows exposes. Unsupported providers and access restrictions are shown as unavailable—not guessed."; color: "#8ea1b8"; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Rectangle { Layout.fillWidth: true; height: 1; color: "#263548" }
                                        Text { text: "PRIVACY BY DESIGN"; color: "#76a9ff"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.3 }
                                        Text { text: "No serial numbers, MAC addresses, UUIDs or other persistent hardware identifiers are collected."; color: "#d0dbea"; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Item { Layout.fillHeight: true }
                                        Text { text: "READ-ONLY MODE"; color: "#45c995"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.2 }
                                    }
                                }
                            }
                            Item { Layout.preferredHeight: 10 }
                        }
                    }

                    // HARDWARE
                    RowLayout {
                        spacing: 0
                        Rectangle {
                            Layout.preferredWidth: 245; Layout.fillHeight: true; color: "#0e1621"
                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 16; spacing: 8
                                Text { text: "CATEGORIES"; color: "#8294aa"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.4; Layout.bottomMargin: 8 }
                                ListView {
                                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 4
                                    model: diagnostics.hardwareCategories
                                    delegate: Button {
                                        required property var modelData
                                        width: ListView.view.width; implicitHeight: 42
                                        onClicked: { hardwareCategory = modelData.key; diagnostics.selectCategory(modelData.key) }
                                        background: Rectangle {
                                            radius: 9
                                            color: modelData.key === hardwareCategory ? "#1a304b" : (parent.hovered ? "#152333" : "transparent")
                                            border.width: modelData.key === hardwareCategory ? 1 : 0
                                            border.color: "#315783"
                                            Rectangle { width: 3; radius: 2; anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; color: "#68a5ff"; visible: modelData.key === hardwareCategory }
                                        }
                                        contentItem: RowLayout {
                                            spacing: 8
                                            Text { text: modelData.label; color: modelData.key === hardwareCategory ? "#f1f6ff" : "#c6d3e2"; font.pixelSize: 11; font.weight: modelData.key === hardwareCategory ? Font.DemiBold : Font.Medium; Layout.fillWidth: true; elide: Text.ElideRight }
                                            Rectangle { radius: 6; color: modelData.key === hardwareCategory ? "#27466a" : "#1a2838"; implicitWidth: 26; implicitHeight: 21
                                                Text { anchors.centerIn: parent; text: modelData.count; color: modelData.key === hardwareCategory ? "#c7e0ff" : "#9aacc1"; font.pixelSize: 9; font.weight: Font.DemiBold }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        Rectangle { width: 1; Layout.fillHeight: true; color: "#202b39" }
                        ColumnLayout {
                            Layout.fillWidth: true; Layout.fillHeight: true; Layout.margins: 24; spacing: 16
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    spacing: 4
                                    Text { text: "Hardware inventory"; color: "#eff4fb"; font.pixelSize: 20; font.weight: Font.DemiBold }
                                    Text { text: "Read-only facts returned by Windows and the native probe."; color: "#8193a9"; font.pixelSize: 11 }
                                }
                                Item { Layout.fillWidth: true }
                                TextField {
                                    id: hardwareSearch
                                    placeholderText: "Search hardware properties…"
                                    implicitWidth: 280; implicitHeight: 40
                                    color: "#f0f5fc"; placeholderTextColor: "#91a2b7"
                                    selectionColor: "#315f99"; selectedTextColor: "#ffffff"
                                    leftPadding: 14; rightPadding: 12
                                    background: Rectangle { radius: 10; color: "#111c2a"; border.color: parent.activeFocus ? "#4c8fe8" : "#304258"; border.width: parent.activeFocus ? 2 : 1 }
                                    onTextChanged: diagnostics.filterHardware(text)
                                }
                            }
                            Surface {
                                Layout.fillWidth: true; Layout.fillHeight: true
                                ColumnLayout {
                                    anchors.fill: parent; anchors.margins: 12; spacing: 0
                                    RowLayout {
                                        Layout.fillWidth: true; Layout.preferredHeight: 40
                                        Text { text: "PROPERTY"; color: "#91a5bd"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.2; Layout.leftMargin: 14; Layout.fillWidth: true }
                                        Text { text: "REPORTED VALUE"; color: "#91a5bd"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.2; Layout.preferredWidth: parent.width * 0.52 }
                                        Text { text: "ACTION"; color: "#91a5bd"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.2; Layout.preferredWidth: 58 }
                                    }
                                    Rectangle { Layout.fillWidth: true; height: 1; color: "#283648" }
                                    ListView {
                                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 1
                                        model: diagnostics.hardwareRows
                                        delegate: Rectangle {
                                            required property var modelData
                                            id: hardwareRow
                                            width: ListView.view.width; height: 64; radius: 7
                                            property bool hovered: false
                                            color: hovered ? "#1a2b40" : (index % 2 ? "#101a27" : "#131f2d")
                                            border.width: hovered ? 1 : 0
                                            border.color: "#2c496b"
                                            HoverHandler { onHoveredChanged: hardwareRow.hovered = hovered }
                                            RowLayout {
                                                anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                                                ColumnLayout {
                                                    Layout.fillWidth: true; spacing: 4
                                                    Text { text: modelData.name; color: "#f0f5fc"; font.pixelSize: 12; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                                                    Text { text: modelData.item; color: "#91a5bd"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1 }
                                                }
                                                Text { text: modelData.value; color: "#e2ebf6"; font.pixelSize: 11; wrapMode: Text.Wrap; Layout.preferredWidth: parent.width * 0.51; maximumLineCount: 2; elide: Text.ElideRight }
                                                Button {
                                                    text: "Copy"; implicitWidth: 54; implicitHeight: 28
                                                    onClicked: diagnostics.copyValue(modelData.value)
                                                    contentItem: Text { text: parent.text; color: "#bcd8fb"; font.pixelSize: 9; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                    background: Rectangle { radius: 7; color: parent.hovered ? "#28476a" : "#1b2d43"; border.color: "#304d70"; border.width: 1 }
                                                }
                                            }
                                        }
                                        Column {
                                            anchors.centerIn: parent; spacing: 7
                                            visible: diagnostics.hardwareRows.length === 0
                                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "⌕"; color: "#6fa7ed"; font.pixelSize: 28 }
                                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: hardwareSearch.text.length ? "No matching properties" : "No properties to display"; color: "#d5e0ed"; font.pixelSize: 13; font.weight: Font.DemiBold }
                                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: hardwareSearch.text.length ? "Try a different search term." : "Run a scan to populate this hardware category."; color: "#91a3b9"; font.pixelSize: 10 }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // DIAGNOSTICS
                    Flickable {
                        clip: true; contentHeight: diagnosticsColumn.implicitHeight + 60
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                        ColumnLayout {
                            id: diagnosticsColumn; width: parent.width - 68; anchors.horizontalCenter: parent.horizontalCenter; spacing: 18
                            Item { Layout.preferredHeight: 8 }
                            Text { text: "System diagnostics"; color: "#eff4fb"; font.pixelSize: 24; font.weight: Font.DemiBold }
                            Text { text: "Checks are based on collected evidence. Unknown values are never treated as failures."; color: "#8294aa"; font.pixelSize: 12 }
                            GridLayout {
                                Layout.fillWidth: true; columns: 4; columnSpacing: 12
                                Repeater {
                                    model: [
                                        {label:"TOTAL CHECKS", value: diagnostics.diagnosticRows.length, color:"#83a9d8"},
                                        {label:"OK", value: diagnostics.diagnosticRows.filter(x => x.status === "OK").length, color:"#45c995"},
                                        {label:"WARNINGS", value: diagnostics.diagnosticRows.filter(x => x.status === "WARNING").length, color:"#e8b65c"},
                                        {label:"INFO", value: diagnostics.diagnosticRows.filter(x => x.status !== "OK" && x.status !== "WARNING").length, color:"#79a5e7"}
                                    ]
                                    delegate: Surface {
                                        required property var modelData
                                        Layout.fillWidth: true; Layout.preferredHeight: 92
                                        Column { anchors.fill: parent; anchors.margins: 16; spacing: 8
                                            Text { text: modelData.label; color: "#778ba2"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1 }
                                            Text { text: modelData.value; color: modelData.color; font.pixelSize: 25; font.weight: Font.DemiBold }
                                        }
                                    }
                                }
                            }
                            Surface {
                                Layout.fillWidth: true; Layout.preferredHeight: Math.max(220, diagnosticList.contentHeight + 30)
                                ListView {
                                    id: diagnosticList
                                    anchors.fill: parent; anchors.margins: 16; spacing: 8
                                    model: diagnostics.diagnosticRows
                                    delegate: Rectangle {
                                        required property var modelData
                                        width: ListView.view.width; height: 72; radius: 9
                                        color: "#141f2d"; border.color: "#233247"; border.width: 1
                                        RowLayout {
                                            anchors.fill: parent; anchors.margins: 14; spacing: 12
                                            Rectangle { width: 4; Layout.fillHeight: true; radius: 2; color: modelData.status === "OK" ? "#45c995" : modelData.status === "WARNING" ? "#e8b65c" : "#6e9de1" }
                                            ColumnLayout { Layout.fillWidth: true; spacing: 4
                                                Text { text: modelData.name; color: "#e3ebf5"; font.pixelSize: 12; font.weight: Font.DemiBold }
                                                Text { text: modelData.detail; color: "#8294aa"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                                            }
                                            Text { text: modelData.status; color: modelData.status === "WARNING" ? "#e8b65c" : modelData.status === "OK" ? "#45c995" : "#82a9df"; font.pixelSize: 9; font.weight: Font.Bold }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // REPORTS & HISTORY
                    Flickable {
                        clip: true; contentHeight: reportsColumn.implicitHeight + 60
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                        ColumnLayout {
                            id: reportsColumn; width: parent.width - 68; anchors.horizontalCenter: parent.horizontalCenter; spacing: 18
                            Item { Layout.preferredHeight: 8 }
                            Text { text: "Reports & history"; color: "#eff4fb"; font.pixelSize: 24; font.weight: Font.DemiBold }
                            Text { text: "Export a portable report or review previous local scans."; color: "#8294aa"; font.pixelSize: 12 }
                            Surface {
                                Layout.fillWidth: true; Layout.preferredHeight: 176
                                ColumnLayout {
                                    anchors.fill: parent; anchors.margins: 20; spacing: 12
                                    Text { text: "EXPORT CURRENT REPORT"; color: "#82a9df"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.3 }
                                    Text { text: "Choose a format"; color: "#eaf0f8"; font.pixelSize: 17; font.weight: Font.DemiBold }
                                    Text { text: "Reports include the inventory, diagnostic checks and any collection limitations."; color: "#8294aa"; font.pixelSize: 11 }
                                    RowLayout {
                                        spacing: 10
                                        Repeater {
                                            model: [{label:"Export HTML",key:"html"},{label:"Export JSON",key:"json"},{label:"Export text",key:"text"}]
                                            delegate: Button {
                                                required property var modelData
                                                text: modelData.label
                                                onClicked: diagnostics.exportReport(modelData.key)
                                                contentItem: Text { text: parent.text; color: "#e7eff9"; font.pixelSize: 10; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                background: Rectangle { radius: 8; color: parent.hovered ? "#263b55" : "#1a2a3d"; border.color: "#304761"; border.width: 1 }
                                                implicitHeight: 36; implicitWidth: 112
                                            }
                                        }
                                    }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout { spacing: 4
                                    Text { text: "Local scan history"; color: "#eaf0f8"; font.pixelSize: 17; font.weight: Font.DemiBold }
                                    Text { text: diagnostics.historyMessage; color: "#8294aa"; font.pixelSize: 11 }
                                }
                                Item { Layout.fillWidth: true }
                                Button { text: "Compare latest scans"; enabled: diagnostics.historyRows.length >= 2; onClicked: diagnostics.compareHistory(); implicitHeight: 36 }
                                Button { text: "Refresh"; onClicked: diagnostics.refreshHistory(); implicitHeight: 36 }
                            }
                            Surface {
                                Layout.fillWidth: true; Layout.preferredHeight: Math.max(160, historyList.contentHeight + 30)
                                ListView {
                                    id: historyList
                                    anchors.fill: parent; anchors.margins: 14; spacing: 8
                                    model: diagnostics.historyRows
                                    delegate: Rectangle {
                                        required property var modelData
                                        width: ListView.view.width; height: 66; radius: 9; color: "#141f2d"
                                        RowLayout {
                                            anchors.fill: parent; anchors.margins: 13
                                            ColumnLayout { Layout.fillWidth: true; spacing: 3
                                                Text { text: modelData.computer + " · " + modelData.processor; color: "#e1eaf5"; font.pixelSize: 11; font.weight: Font.DemiBold; elide: Text.ElideRight }
                                                Text { text: modelData.date; color: "#8294aa"; font.pixelSize: 9 }
                                            }
                                            Text { text: modelData.checks + " checks"; color: "#91a8c5"; font.pixelSize: 10 }
                                        }
                                    }
                                    Text { anchors.centerIn: parent; visible: diagnostics.historyRows.length === 0; text: "Your scan history will appear here."; color: "#8294aa"; font.pixelSize: 11 }
                                }
                            }
                            Surface {
                                visible: diagnostics.comparisonRows.length > 0
                                Layout.fillWidth: true
                                Layout.preferredHeight: Math.min(360, comparisonList.contentHeight + 76)
                                ColumnLayout {
                                    anchors.fill: parent; anchors.margins: 16; spacing: 10
                                    Text { text: "LATEST HARDWARE COMPARISON"; color: "#82a9df"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 1.2 }
                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text { text: "CATEGORY"; color: "#8294aa"; font.pixelSize: 9; font.weight: Font.Bold; Layout.preferredWidth: 130 }
                                        Text { text: "PREVIOUS"; color: "#8294aa"; font.pixelSize: 9; font.weight: Font.Bold; Layout.fillWidth: true }
                                        Text { text: "CURRENT"; color: "#8294aa"; font.pixelSize: 9; font.weight: Font.Bold; Layout.fillWidth: true }
                                    }
                                    ListView {
                                        id: comparisonList
                                        Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 6
                                        model: diagnostics.comparisonRows
                                        delegate: RowLayout {
                                            required property var modelData
                                            width: ListView.view.width; height: 44; spacing: 10
                                            Text { text: modelData.category; color: "#e3ebf5"; font.pixelSize: 10; font.weight: Font.DemiBold; Layout.preferredWidth: 130; elide: Text.ElideRight }
                                            Text { text: modelData.before; color: "#a1b4cc"; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                                            Text { text: modelData.after; color: "#e1eaf5"; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // ABOUT
                    Flickable {
                        clip: true; contentHeight: aboutColumn.implicitHeight + 60
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                        ColumnLayout {
                            id: aboutColumn; width: Math.min(parent.width - 68, 900); anchors.horizontalCenter: parent.horizontalCenter; spacing: 18
                            Item { Layout.preferredHeight: 8 }
                            Text { text: "Built for clarity."; color: "#eff4fb"; font.pixelSize: 26; font.weight: Font.DemiBold }
                            Text { text: "A privacy-conscious Windows hardware inventory and diagnostics workspace."; color: "#8294aa"; font.pixelSize: 12 }
                            Surface {
                                Layout.fillWidth: true; Layout.preferredHeight: 160
                                ColumnLayout { anchors.fill: parent; anchors.margins: 22; spacing: 8
                                    Text { text: "SPOOFER DIAGNOSTICS"; color: "#82a9df"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.5 }
                                    Text { text: "Version " + diagnostics.version; color: "#eaf0f8"; font.pixelSize: 20; font.weight: Font.DemiBold }
                                    Text { text: "Native Windows inventory · Evidence-based checks · Local reports"; color: "#8294aa"; font.pixelSize: 11 }
                                }
                            }
                            Surface {
                                Layout.fillWidth: true; Layout.preferredHeight: 200
                                ColumnLayout { anchors.fill: parent; anchors.margins: 22; spacing: 10
                                    Text { text: "Privacy & collection policy"; color: "#eaf0f8"; font.pixelSize: 15; font.weight: Font.DemiBold }
                                    Text { text: "The application performs read-only system inspection. It does not change hardware configuration or system identifiers. Persistent unique identifiers such as serial numbers, MAC addresses, SMBIOS UUIDs and device instance IDs are intentionally excluded."; color: "#9aabc0"; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                    Text { text: "Some information may be unavailable depending on Windows edition, firmware, permissions or hardware provider support. Unavailable information is not fabricated."; color: "#9aabc0"; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
