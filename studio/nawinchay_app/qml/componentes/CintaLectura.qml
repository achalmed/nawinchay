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

        // el riel: lo leído aquí en el acento, el resto apenas marcado; sin bordes
        Rectangle {
            id: base
            y: Kirigami.Units.gridUnit * 0.7
            width: parent.width
            height: Kirigami.Units.smallSpacing
            radius: height / 2
            color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.12)
        }
        Rectangle {
            y: base.y
            width: Math.max(base.height, base.width * lector.fraccion)
            height: base.height
            radius: base.radius
            color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.65)
        }
        // cada glosa, un punto de su color (un dato de la anotación) sobre el riel
        Repeater {
            model: lector.marcas
            delegate: Rectangle {
                required property var modelData
                width: Kirigami.Units.smallSpacing * 1.5
                height: width
                radius: width / 2
                x: modelData.fraccion * riel.width - width / 2
                y: base.y - height - Kirigami.Units.smallSpacing / 2
                color: modelData.color
            }
        }
        // dónde va esta lectura: un tirador redondo del acento con el borde del fondo
        Rectangle {
            width: Kirigami.Units.smallSpacing * 3
            height: width
            radius: width / 2
            x: lector.fraccion * riel.width - width / 2
            y: base.y + base.height / 2 - height / 2
            color: Kirigami.Theme.highlightColor
            border.width: 2
            border.color: Kirigami.Theme.backgroundColor
        }
        // dónde quedó cada uno de los otros lectores: una muesca y su nombre en letra pequeña
        Repeater {
            model: lector.otrosLectores
            delegate: Item {
                required property var modelData
                x: Math.max(0, Math.min(riel.width - width, modelData.fraccion * riel.width - width / 2))
                y: base.y + base.height + Kirigami.Units.smallSpacing / 2
                width: etiquetaOtro.implicitWidth
                height: etiquetaOtro.implicitHeight
                QQC2.Label {
                    id: etiquetaOtro
                    text: modelData.texto
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    opacity: 0.7
                }
            }
        }
        Repeater {
            model: lector.otrosLectores
            delegate: Rectangle {
                required property var modelData
                width: 2
                height: base.height + Kirigami.Units.smallSpacing * 2
                radius: width / 2
                x: modelData.fraccion * riel.width - 1
                y: base.y - Kirigami.Units.smallSpacing
                color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.55)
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
