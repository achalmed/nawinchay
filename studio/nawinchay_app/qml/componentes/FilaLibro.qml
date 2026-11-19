// FilaLibro.qml — un libro en la Biblioteca (maqueta aprobada): la tapa (la portada de Calibre o el icono de su formato);
// el título; «autores · año · formato · clave»; la barra de avance con la marca de aquí (acento) y la del lector que va
// delante (tenue); el estado («Aquí, p. 47 (hoja 59) · KOReader, hoja 31 · pasada 2 en curso» o «KOReader va delante: …»
// con «Seguir ahí»); a la derecha, las horas, los subrayados y lo que queda sin ficha. Clic: abrirlo donde quedó.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.ItemDelegate {
    id: raiz
    property var fila: ({})
    property bool angosto: false
    signal abrir()
    signal seguir()

    Layout.leftMargin: Kirigami.Units.largeSpacing
    Layout.rightMargin: Kirigami.Units.largeSpacing
    enabled: fila.existe !== false
    onClicked: raiz.abrir()
    Accessible.name: "Abrir " + (fila.titulo || "")

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Item {
            Layout.preferredWidth: Kirigami.Units.gridUnit * (raiz.angosto ? 2.5 : 3)
            Layout.preferredHeight: Layout.preferredWidth * 1.4
            Layout.alignment: Qt.AlignTop
            Image {
                id: tapa
                anchors.fill: parent
                source: raiz.fila.portada || ""
                visible: status === Image.Ready
                fillMode: Image.PreserveAspectCrop
                sourceSize.width: width * 2
                asynchronous: true
                cache: true
            }
            Kirigami.Icon {
                anchors.centerIn: parent
                visible: !tapa.visible
                source: raiz.fila.icono || "application-pdf"
                implicitWidth: Kirigami.Units.iconSizes.medium
                implicitHeight: implicitWidth
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing / 2
            QQC2.Label { text: raiz.fila.titulo || ""; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
            QQC2.Label { text: raiz.fila.detalle || ""; opacity: 0.7; elide: Text.ElideRight; Layout.fillWidth: true }

            // la barra: lo leído aquí y la marca del lector que va delante
            Item {
                Layout.fillWidth: true
                Layout.maximumWidth: Kirigami.Units.gridUnit * 26
                Layout.preferredHeight: Kirigami.Units.smallSpacing * 3
                visible: (raiz.fila.fraccion || 0) > 0 || (raiz.fila.fraccionOtro || -1) >= 0
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width
                    height: Kirigami.Units.smallSpacing
                    radius: height / 2
                    color: Kirigami.Theme.alternateBackgroundColor
                    border.color: Kirigami.Theme.disabledTextColor
                    border.width: 0.5
                    Rectangle {
                        width: parent.width * Math.min(1, raiz.fila.fraccion || 0)
                        height: parent.height
                        radius: parent.radius
                        color: Kirigami.Theme.highlightColor
                    }
                }
                Rectangle {          // el otro lector
                    visible: (raiz.fila.fraccionOtro || -1) >= 0
                    x: parent.width * Math.min(1, Math.max(0, raiz.fila.fraccionOtro || 0)) - width / 2
                    anchors.verticalCenter: parent.verticalCenter
                    width: Kirigami.Units.smallSpacing / 1.5
                    height: parent.height
                    color: Kirigami.Theme.disabledTextColor
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label {
                    text: raiz.fila.estado || ""
                    visible: text !== ""
                    opacity: 0.7
                    elide: Text.ElideRight
                    Layout.fillWidth: !seguirAhi.visible
                    Layout.maximumWidth: seguirAhi.visible ? implicitWidth : -1
                }
                QQC2.Button {
                    id: seguirAhi
                    visible: !!(raiz.fila.seguir && raiz.fila.seguir.origen)
                    text: "Seguir ahí"
                    flat: true
                    icon.name: "go-jump"
                    onClicked: raiz.seguir()
                    Accessible.name: "Seguir donde va " + (raiz.fila.seguir ? raiz.fila.seguir.origen : "")
                }
                Item { Layout.fillWidth: seguirAhi.visible }
            }
            QQC2.Label {              // a ancho de celular, las cifras debajo
                visible: raiz.angosto
                text: [raiz.fila.tiempo].concat(raiz.fila.metricas || []).filter(x => x).join(" · ")
                opacity: 0.7
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }

        ColumnLayout {
            visible: !raiz.angosto
            Layout.alignment: Qt.AlignTop | Qt.AlignRight
            spacing: 0
            QQC2.Label { text: raiz.fila.tiempo || ""; font.bold: true; visible: text !== ""; Layout.alignment: Qt.AlignRight; font.features: { "tnum": 1 } }
            Repeater {
                model: raiz.fila.metricas || []
                QQC2.Label { required property string modelData; text: modelData; opacity: 0.7; Layout.alignment: Qt.AlignRight; font.features: { "tnum": 1 } }
            }
        }
    }
}
