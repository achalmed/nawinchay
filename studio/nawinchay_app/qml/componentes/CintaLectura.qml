// CintaLectura.qml — el libro entero de punta a punta: lo leído, una marca por glosa (del color de su intención) y dónde
// quedó cada uno de los otros lectores (KOReader, Zotero, Yachay). Un clic lleva a esa parte del libro.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

RowLayout {
    id: raiz
    readonly property var lector: studio.lector
    spacing: Kirigami.Units.largeSpacing

    Item {
        id: riel
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.2
        Layout.leftMargin: Kirigami.Units.largeSpacing
        Accessible.name: "La cinta de la lectura"

        Rectangle {
            id: base
            y: Kirigami.Units.gridUnit * 0.7
            width: parent.width
            height: Kirigami.Units.smallSpacing
            radius: height / 2
            color: Kirigami.Theme.alternateBackgroundColor
            border.color: Kirigami.Theme.disabledTextColor
            border.width: 1
        }
        Rectangle {
            y: base.y
            width: base.width * lector.fraccion
            height: base.height
            radius: base.radius
            color: Kirigami.Theme.disabledTextColor
        }
        Repeater {
            model: lector.marcas
            delegate: Rectangle {
                required property var modelData
                x: modelData.fraccion * riel.width - 1
                y: base.y - Kirigami.Units.smallSpacing * 1.5
                width: 2
                height: Kirigami.Units.smallSpacing * 1.5
                color: modelData.color
            }
        }
        Rectangle {
            x: lector.fraccion * riel.width - width / 2
            y: base.y - Kirigami.Units.smallSpacing
            width: 3
            height: base.height + Kirigami.Units.smallSpacing * 2
            color: Kirigami.Theme.highlightColor
        }
        Repeater {
            model: lector.otrosLectores
            delegate: QQC2.Label {
                required property var modelData
                x: Math.max(0, Math.min(riel.width - width, modelData.fraccion * riel.width - width / 2))
                y: base.y + base.height + Kirigami.Units.smallSpacing / 2
                text: "▴ " + modelData.texto
                font: Kirigami.Theme.smallFont
                opacity: 0.75
            }
        }
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: (m) => lector.irAFraccion(m.x / riel.width)
        }
    }
    QQC2.Label {
        text: Math.round(lector.fraccion * 100) + " %"
        Layout.rightMargin: Kirigami.Units.largeSpacing
        font.features: { "tnum": 1 }
    }
}
