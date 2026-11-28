import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    width: 1920; height: 1080
    color: "#000000"
    property color foreground: "#dddddd"
    property color muted: "#888888"

    Connections {
        target: sddm
        function onLoginFailed() { message.text = "Login failed"; password.text = ""; password.forceActiveFocus() }
        function onLoginSucceeded() { message.text = "Signing in..." }
    }
    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(360, parent.width - 40)
        spacing: 12
        Text { text: Qt.formatDateTime(new Date(), "HH:mm"); color: "white"; font.family: "JetBrains Mono"; font.pixelSize: 32; Layout.alignment: Qt.AlignHCenter
            Timer { interval: 10000; running: true; repeat: true; onTriggered: parent.text = Qt.formatDateTime(new Date(), "HH:mm") }
        }
        Text { text: "SIGN IN"; color: root.muted; font.family: "JetBrains Mono"; font.pixelSize: 12; Layout.topMargin: 16 }
        ComboBox {
            id: user; Layout.fillWidth: true; model: userModel; textRole: "name"; currentIndex: userModel.lastIndex
            delegate: ItemDelegate { width: user.width; text: model.name; highlighted: user.highlightedIndex === index }
        }
        TextField {
            id: password; Layout.fillWidth: true; placeholderText: "Password"; echoMode: TextInput.Password; focus: true
            onAccepted: sddm.login(user.currentText, password.text, session.currentIndex)
            color: root.foreground; placeholderTextColor: root.muted; font.family: "JetBrains Mono"
            background: Rectangle { color: "black"; border.color: password.activeFocus ? "white" : root.muted; border.width: 1 }
        }
        ComboBox {
            id: session; Layout.fillWidth: true; model: sessionModel; textRole: "name"; currentIndex: sessionModel.lastIndex
            delegate: ItemDelegate { width: session.width; text: model.name; highlighted: session.highlightedIndex === index }
        }
        Button { Layout.fillWidth: true; text: "SIGN IN"; onClicked: sddm.login(user.currentText, password.text, session.currentIndex) }
        Text { id: message; color: "#dddddd"; font.family: "JetBrains Mono"; font.pixelSize: 12; Layout.alignment: Qt.AlignHCenter }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            Button { text: "RESTART"; visible: sddm.canReboot; onClicked: sddm.reboot() }
            Button { text: "POWER OFF"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
        }
    }
}
