// LectorPdf.qml — el PDF hoja tras hoja, pintado por QtPdf (PdfPageImage), con las glosas encima (cada rectángulo en
// fracciones de la hoja, del color de su intención: un dato de la anotación) y la selección. Arrastrar selecciona: los
// dos puntos (en puntos del PDF) van a Python, que saca el texto y los rectángulos; la rueda desplaza; Ctrl+rueda acerca.
// El blanco del papel es del documento (PaginaQtPdf de gui-comun).
import QtQuick
import QtQuick.Pdf
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Item {
    id: raiz
    readonly property var lector: studio.lector
    property real zoom: 0                        // 0: ajustar al ancho; si no, píxeles por punto
    readonly property real anchoHoja: documento.pageCount > 0 ? documento.pagePointSize(0).width : 595
    readonly property real escala: zoom > 0 ? zoom
                                            : Math.min(2.5, Math.max(0.3, (hojas.width - Kirigami.Units.gridUnit * 2) / anchoHoja))

    PdfDocument { id: documento; source: lector.rutaUrl }

    Connections {
        target: lector
        function onIrA(n, f) {
            if (lector.formato !== "pdf") return
            hojas.positionViewAtIndex(Math.max(0, n - 1), ListView.Beginning)
            if (f > 0) hojas.contentY += Math.max(0, f * documento.pagePointSize(n - 1).height * raiz.escala - Kirigami.Units.gridUnit * 3)
        }
    }
    Connections {
        target: studio.espacio
        function onPedir(nombre, datos) {
            if (nombre === "ajustar" && lector.formato === "pdf")
                raiz.zoom = 0
            if (nombre === "zoom" && lector.formato === "pdf")
                raiz.zoom = Math.max(0.3, Math.min(4, (raiz.zoom > 0 ? raiz.zoom : raiz.escala) * (datos.paso > 0 ? 1.15 : 1 / 1.15)))
        }
    }

    ListView {
        id: hojas
        anchors.fill: parent
        model: documento.pageCount
        spacing: Kirigami.Units.largeSpacing
        clip: true
        cacheBuffer: height
        topMargin: Kirigami.Units.largeSpacing
        bottomMargin: Kirigami.Units.largeSpacing
        boundsBehavior: Flickable.StopAtBounds
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}

        property bool ubicada: false            // hasta ubicarse donde quedó, el desplazamiento no cuenta como lectura
        onContentYChanged: if (ubicada) vigia.restart()
        Timer {
            id: vigia
            interval: 250
            onTriggered: lector.fijarHoja(hojas.indexAt(hojas.width / 2, hojas.contentY + hojas.height / 3) + 1)
        }
        Component.onCompleted: Qt.callLater(() => {
            hojas.positionViewAtIndex(Math.max(0, lector.hoja - 1), ListView.Beginning)
            hojas.ubicada = true
        })

        WheelHandler {
            acceptedModifiers: Qt.ControlModifier
            onWheel: (e) => raiz.zoom = Math.max(0.3, Math.min(4, (raiz.zoom > 0 ? raiz.zoom : raiz.escala) * (e.angleDelta.y > 0 ? 1.1 : 1 / 1.1)))
        }

        delegate: Item {
            id: hoja
            required property int index
            readonly property int numero: index + 1
            readonly property size tam: documento.pagePointSize(index)
            width: hojas.width
            height: tam.height * raiz.escala

            Rectangle {
                id: papel
                anchors.horizontalCenter: parent.horizontalCenter
                width: hoja.tam.width * raiz.escala
                height: hoja.tam.height * raiz.escala
                color: "transparent"
                border.color: Kirigami.Theme.disabledTextColor
                border.width: 1

                // como PaginaQtPdf de gui-comun (que no se exporta en su qmldir): QtPdf pinta la página sin fondo y
                // devuelve currentFrame a 0 al cargar; el papel blanco es del documento (lo que da al imprimirse, lo que
                // muestra Okular) y el fotograma se fija a mano
                Rectangle { anchors.fill: imagen; color: "white" }
                PdfPageImage {
                    id: imagen
                    function fijar() { if (currentFrame !== hoja.index) currentFrame = hoja.index }
                    anchors.fill: parent
                    anchors.margins: 1
                    document: documento
                    currentFrame: hoja.index
                    onStatusChanged: fijar()
                    onDocumentChanged: fijar()
                    Component.onCompleted: fijar()
                    asynchronous: true
                    sourceSize.width: papel.width * Screen.devicePixelRatio * 1.5
                    sourceSize.height: papel.height * Screen.devicePixelRatio * 1.5
                }

                // las glosas de esta hoja (de todos los lectores)
                Repeater {
                    model: { lector.revision; return lector.rectsDeHoja(hoja.numero) }
                    delegate: Rectangle {
                        required property var modelData
                        x: modelData.x * papel.width
                        y: modelData.y * papel.height
                        width: modelData.ancho * papel.width
                        height: modelData.alto * papel.height
                        color: modelData.color
                        opacity: modelData.propia ? 0.38 : 0.24
                        radius: 2
                    }
                }
                // la selección en curso
                Repeater {
                    model: lector.seleccionHoja === hoja.numero ? lector.seleccionRects : []
                    delegate: Rectangle {
                        required property var modelData
                        x: modelData[1] * papel.width
                        y: modelData[2] * papel.height
                        width: modelData[3] * papel.width
                        height: modelData[4] * papel.height
                        color: Kirigami.Theme.highlightColor
                        opacity: 0.35
                    }
                }
                // el recuadro mientras se arrastra
                Rectangle {
                    id: arrastre
                    visible: false
                    color: "transparent"
                    border.color: Kirigami.Theme.highlightColor
                    border.width: 1
                }

                MouseArea {
                    anchors.fill: parent
                    preventStealing: true
                    cursorShape: Qt.IBeamCursor
                    property point inicio
                    onPressed: (m) => {
                        inicio = Qt.point(m.x, m.y)
                        arrastre.x = m.x; arrastre.y = m.y; arrastre.width = 0; arrastre.height = 0
                        arrastre.visible = true
                    }
                    onPositionChanged: (m) => {
                        arrastre.x = Math.min(inicio.x, m.x); arrastre.y = Math.min(inicio.y, m.y)
                        arrastre.width = Math.abs(m.x - inicio.x); arrastre.height = Math.abs(m.y - inicio.y)
                    }
                    onReleased: (m) => {
                        arrastre.visible = false
                        if (Math.abs(m.x - inicio.x) < 3 && Math.abs(m.y - inicio.y) < 3) { lector.limpiarSeleccion(); return }
                        lector.seleccionarPdf(hoja.numero, inicio.x / raiz.escala, inicio.y / raiz.escala, m.x / raiz.escala, m.y / raiz.escala)
                    }
                }
            }
        }
    }
}
