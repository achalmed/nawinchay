// LectorFlujo.qml — el EPUB que vuelve a fluir: un capítulo a la vez en un TextEdit de solo lectura, con la fuente, el
// tamaño, el interlineado, la columna y el fondo que elija quien lee en «Aa» (el papel y el sepia son colores del
// documento, como el blanco del PDF, y vienen de Python como dato). Las glosas las pinta Python sobre el mismo QTextDocument (`pintarFlujo`), sin
// recargar el texto; la selección (dos posiciones del documento) va a Python, que la vuelve xpointers y una cita. Un clic
// sobre un resaltado abre su menú (MenuGlosa).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Flickable {
    id: raiz
    readonly property var lector: studio.lector
    readonly property real margen: Kirigami.Units.gridUnit * 2
    clip: true
    contentWidth: width
    contentHeight: columna.height + margen * 2
    boundsBehavior: Flickable.StopAtBounds
    // la barra, fuera de la franja con que el borde del margen recoge el ratón (como en el PDF)
    QQC2.ScrollBar.vertical: QQC2.ScrollBar {
        parent: raiz.parent
        anchors.top: raiz.top
        anchors.bottom: raiz.bottom
        anchors.right: raiz.right
        anchors.rightMargin: 14
    }

    function pintar() { lector.pintarFlujo(texto.textDocument) }

    Rectangle {               // el fondo de la hoja: el del tema o el del documento (papel, sepia)
        parent: raiz
        anchors.fill: parent
        z: -1
        color: raiz.lector.colorFondo !== "" ? raiz.lector.colorFondo : Kirigami.Theme.backgroundColor
    }
    property bool ubicada: false
    onContentYChanged: if (ubicada) vigia.restart()
    Component.onCompleted: Qt.callLater(() => { raiz.ubicada = true })
    Timer {
        id: vigia
        interval: 400
        onTriggered: { lector.fijarFraccionCapitulo(raiz.contentY / Math.max(1, raiz.contentHeight - raiz.height)); lector.actividad() }
    }
    Connections {
        target: lector
        function onRevisionChanged() { Qt.callLater(raiz.pintar) }
        function onAjustesCambiados() { Qt.callLater(raiz.pintar) }          // el interlineado se aplica sobre el documento
        function onMarcarFlujo(i, f) { Qt.callLater(() => texto.select(i, f)) }
        function onIrA(n, f) {
            if (lector.formato === "pdf") return
            Qt.callLater(() => { raiz.contentY = Math.max(0, f * texto.height - raiz.height / 3) })
        }
    }
    FontMetrics { id: medidas; font: texto.font }
    MenuGlosa { id: menuGlosa }

    ColumnLayout {
        id: columna
        x: Math.max(raiz.margen, (raiz.width - width) / 2)
        y: raiz.margen
        width: Math.min(raiz.width - raiz.margen * 2, medidas.averageCharacterWidth * lector.columna * 1.9)
        spacing: Kirigami.Units.largeSpacing

        QQC2.Label {
            text: lector.tituloCapitulo
            color: lector.colorTexto !== "" ? lector.colorTexto : Kirigami.Theme.textColor
            opacity: 0.7
            Layout.fillWidth: true
            elide: Text.ElideRight
        }
        TextEdit {
            id: texto
            Layout.fillWidth: true
            readOnly: true
            selectByMouse: true
            persistentSelection: true
            textFormat: TextEdit.RichText
            wrapMode: TextEdit.Wrap
            text: lector.htmlCapitulo
            color: lector.colorTexto !== "" ? lector.colorTexto : Kirigami.Theme.textColor
            selectionColor: Kirigami.Theme.highlightColor
            selectedTextColor: Kirigami.Theme.highlightedTextColor
            font.pointSize: lector.tamanoLetra
            onTextChanged: Qt.callLater(raiz.pintar)
            onSelectedTextChanged: elegido.restart()
            Accessible.name: "Texto del capítulo " + lector.tituloCapitulo
            Timer {
                id: elegido
                interval: 350
                onTriggered: {
                    if (texto.selectedText.length > 0) lector.seleccionarFlujo(texto.selectionStart, texto.selectionEnd)
                    else lector.limpiarSeleccion()
                }
            }
            Connections {
                target: lector
                function onSeleccionCambiada() { if (!lector.haySeleccion && texto.selectedText.length > 0) texto.deselect() }
            }
            // un clic sobre un resaltado (sin arrastrar): su menú
            TapHandler {
                acceptedButtons: Qt.LeftButton
                onSingleTapped: (punto) => {
                    if (texto.selectedText.length > 0) return
                    const clave = lector.glosaEn(texto.positionAt(punto.position.x, punto.position.y))
                    if (clave !== "") menuGlosa.abrirPara(clave)
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit
            QQC2.Button {
                text: "Capítulo anterior"
                icon.name: "go-previous"
                flat: true
                visible: lector.capitulo > 1
                onClicked: lector.paso(-1)
            }
            Item { Layout.fillWidth: true }
            QQC2.Button {
                text: "Capítulo siguiente"
                icon.name: "go-next"
                flat: true
                LayoutMirroring.enabled: true          // la flecha a la derecha del texto: hacia donde se va
                visible: lector.capitulo < lector.capitulos
                onClicked: lector.paso(1)
            }
        }
    }
}
