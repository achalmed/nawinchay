// PanelIndice.qml — a la izquierda de la hoja (maqueta aprobada): en un EPUB o un Markdown, su índice; en un PDF, su índice
// por títulos con la página impresa (si el PDF lo trae) y, debajo, sus hojas, o sus miniaturas (Índice · Miniaturas).
// Clic: ir ahí. Se marca dónde se está leyendo: la fila la calcula Python (`indiceActual`) una vez por movimiento, y cada
// fila trae si abre su parte (`primera`): un PDF de 864 hojas recorría la lista entera en cada desplazamiento.
import QtQuick
import QtQuick.Pdf
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    readonly property bool esPdf: lector.formato === "pdf"
    readonly property bool miniaturas: esPdf && lector.modoIndice === "miniaturas"
    spacing: 0

    // la cabecera, del mismo alto que la barra de la hoja y la del margen: las tres columnas comparten una línea
    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.5
        Layout.leftMargin: Kirigami.Units.largeSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        SelectorSegmentado {
            visible: raiz.esPdf
            titulo: "El índice o las miniaturas"
            compacto: raiz.width < Kirigami.Units.gridUnit * 12
            opciones: [{ clave: "indice", texto: "Índice", icono: "view-list-tree" },
                       { clave: "miniaturas", texto: "Miniaturas", icono: "view-preview" }]
            actual: raiz.miniaturas ? "miniaturas" : "indice"
            onElegida: (clave) => raiz.lector.fijarModoIndice(clave)
        }
        Kirigami.Heading {
            level: 4
            visible: !raiz.esPdf
            text: "Índice"
        }
        Item { Layout.fillWidth: true }
    }
    Kirigami.Separator { Layout.fillWidth: true }

    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: !raiz.miniaturas
        QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
        ListView {
            id: lista
            model: raiz.lector.indice
            clip: true
            currentIndex: raiz.lector.indiceActual
            topMargin: Kirigami.Units.smallSpacing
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
                    id: entrada
                    Layout.fillWidth: true
                    Layout.leftMargin: Kirigami.Units.smallSpacing
                    Layout.rightMargin: Kirigami.Units.smallSpacing
                    leftPadding: Kirigami.Units.largeSpacing * (1 + Math.max(0, (fila.modelData.nivel || 1) - 1))
                    // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
                    // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
                    leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                    topPadding: Kirigami.Units.smallSpacing * 2; bottomPadding: Kirigami.Units.smallSpacing * 2
                    background: FondoSeleccion {
                        elegida: fila.ListView.isCurrentItem
                        sobre: entrada.hovered
                        pulsada: entrada.pressed
                        foco: entrada.visualFocus
                    }
                    contentItem: RowLayout {
                        QQC2.Label { text: fila.modelData.titulo; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true; font.weight: fila.ListView.isCurrentItem ? Font.DemiBold : Font.Normal }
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
            topMargin: Kirigami.Units.smallSpacing
            leftMargin: Kirigami.Units.smallSpacing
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
                readonly property bool elegida: index === raiz.lector.hoja - 1
                onClicked: raiz.lector.irAHoja(index + 1)
                // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
                // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
                leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                topPadding: Kirigami.Units.smallSpacing * 2; bottomPadding: Kirigami.Units.smallSpacing * 2
                background: FondoSeleccion { elegida: celda.elegida; conMarca: false; sobre: celda.hovered; pulsada: celda.pressed; foco: celda.visualFocus }
                Accessible.name: "Ir a la hoja " + (index + 1)
                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.smallSpacing
                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        // el papel (blanco: del documento) con la sombra del tema; la elegida, con el borde del acento
                        Kirigami.ShadowedRectangle {
                            anchors.centerIn: miniatura
                            width: miniatura.paintedWidth
                            height: miniatura.paintedHeight
                            color: "white"
                            border.width: celda.elegida ? 2 : 1
                            border.color: celda.elegida ? Kirigami.Theme.highlightColor
                                        : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.2)
                            shadow.size: Kirigami.Units.smallSpacing * 2
                            shadow.yOffset: 1
                            shadow.color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, 2.5), 0.35)
                        }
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
                        font.pointSize: Kirigami.Theme.smallFont.pointSize
                        font.weight: celda.elegida ? Font.DemiBold : Font.Normal
                        opacity: celda.elegida ? 1 : 0.7
                    }
                }
            }
        }
    }
}
