// PanelIndice.qml — a la izquierda de la hoja (maqueta aprobada): en un EPUB o un Markdown, su índice; en un PDF, su índice
// por títulos con la página impresa (si el PDF lo trae) y, debajo, sus hojas, o sus miniaturas (Índice · Miniaturas).
// Clic: ir ahí. Se marca dónde se está leyendo: la fila la calcula Python (`indiceActual`) una vez por movimiento, y cada
// fila trae si abre su parte (`primera`): un PDF de 864 hojas recorría la lista entera en cada desplazamiento.
import QtQuick
import QtQuick.Pdf
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    readonly property bool esPdf: lector.formato === "pdf"
    readonly property bool miniaturas: esPdf && lector.modoIndice === "miniaturas"
    spacing: 0

    RowLayout {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: raiz.esPdf
        QQC2.TabBar {
            Layout.fillWidth: true
            currentIndex: raiz.miniaturas ? 1 : 0
            QQC2.TabButton { text: "Índice"; onClicked: raiz.lector.fijarModoIndice("indice") }
            QQC2.TabButton { text: "Miniaturas"; onClicked: raiz.lector.fijarModoIndice("miniaturas") }
        }
    }
    Kirigami.Heading {
        level: 5
        visible: !raiz.esPdf
        text: "Índice"
        Layout.margins: Kirigami.Units.largeSpacing
    }

    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: !raiz.miniaturas
        ListView {
            id: lista
            model: raiz.lector.indice
            clip: true
            currentIndex: raiz.lector.indiceActual
            onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain)
            // el encabezado de cada parte («Índice», «Hojas») va en su primera fila: las secciones del ListView se repiten al
            // reposicionarse sobre un modelo de lista de JavaScript
            delegate: ColumnLayout {
                id: fila
                required property var modelData
                required property int index
                width: ListView.view.width
                spacing: 0
                Kirigami.ListSectionHeader {
                    Layout.fillWidth: true
                    visible: raiz.esPdf && !!fila.modelData.primera
                    text: fila.modelData.seccion || ""
                }
                QQC2.ItemDelegate {
                    Layout.fillWidth: true
                    highlighted: fila.ListView.isCurrentItem
                    leftPadding: Kirigami.Units.largeSpacing * (1 + Math.max(0, (fila.modelData.nivel || 1) - 1))
                    contentItem: RowLayout {
                        QQC2.Label { text: fila.modelData.titulo; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                        QQC2.Label { text: fila.modelData.pagina || ""; visible: text !== ""; opacity: 0.6; font.features: { "tnum": 1 } }
                    }
                    onClicked: raiz.lector.irAEntrada(fila.index)
                    Accessible.name: "Ir a " + fila.modelData.titulo
                }
            }
        }
    }

    Loader {
        Layout.fillWidth: true
        Layout.fillHeight: true
        active: raiz.miniaturas
        visible: active
        sourceComponent: GridView {
            id: rejilla
            clip: true
            readonly property int columnas: Math.max(1, Math.floor(width / (Kirigami.Units.gridUnit * 6)))
            cellWidth: width / columnas
            cellHeight: cellWidth * 1.45
            model: documento.pageCount
            currentIndex: raiz.lector.hoja - 1
            onCurrentIndexChanged: positionViewAtIndex(currentIndex, GridView.Contain)
            QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
            PdfDocument { id: documento; source: raiz.lector.rutaUrl }
            delegate: QQC2.ItemDelegate {
                id: celda
                required property int index
                width: rejilla.cellWidth
                height: rejilla.cellHeight
                highlighted: index === raiz.lector.hoja - 1
                onClicked: raiz.lector.irAHoja(index + 1)
                Accessible.name: "Ir a la hoja " + (index + 1)
                contentItem: ColumnLayout {
                    spacing: 2
                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Rectangle { anchors.centerIn: miniatura; width: miniatura.paintedWidth; height: miniatura.paintedHeight; color: "white" }   // el papel: del documento
                        PdfPageImage {
                            id: miniatura
                            anchors.centerIn: parent
                            width: parent.width
                            height: parent.height
                            fillMode: Image.PreserveAspectFit
                            document: documento
                            currentFrame: celda.index
                            asynchronous: true
                            sourceSize.width: width
                            Component.onCompleted: if (currentFrame !== celda.index) currentFrame = celda.index
                            onStatusChanged: if (currentFrame !== celda.index) currentFrame = celda.index
                        }
                    }
                    QQC2.Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: (typeof documento.pageLabel === "function" ? documento.pageLabel(celda.index) : "") || (celda.index + 1)
                        font: Kirigami.Theme.smallFont
                        opacity: 0.7
                    }
                }
            }
        }
    }
}
