// LectorFlujo.qml — el EPUB que vuelve a fluir: un capítulo a la vez en un TextEdit de solo lectura, con la fuente, el
// tamaño, el interlineado, la columna y el fondo que elija quien lee en «Aa» (el papel y el sepia son colores del
// documento, como el blanco del PDF, y vienen de Python como dato). Las glosas las pinta Python sobre el mismo QTextDocument (`pintarFlujo`), sin
// recargar el texto; la selección (dos posiciones del documento) va a Python, que la vuelve xpointers y una cita. Un clic
// sobre un resaltado abre su menú (MenuGlosa).
//
// Lo del Lector inmersivo (decisiones §2.14): la frase que se lee en voz alta la tiñe `pintarVoz` sobre ese mismo
// QTextDocument y la vista la trae a la banda de lectura; mientras la voz arrastra la vista, el vigía del reloj no mira
// (`desplazandoVoz`), porque ese desplazamiento no lo hizo quien lee. El enfoque de línea son dos velos sobre la vista
// (su color lo da Python) con una banda que sigue a la voz si habla y al ratón si calla.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Flickable {
    id: raiz
    readonly property var lector: studio.lector
    readonly property var voz: studio.voz
    readonly property real margen: Kirigami.Units.gridUnit * 2
    // mientras la voz arrastra la vista, el vigía del reloj no mira: ese desplazamiento no lo hizo quien lee (la voz ya
    // le dice al lector por dónde va, y con la frase exacta, no con la estimación del desplazamiento)
    property bool desplazandoVoz: false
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
    // el pasaje que suena: lo tiñe Python sobre el mismo QTextDocument que las glosas (las posiciones del TextEdit y las
    // del documento coinciden), y la vista lo trae a la banda de lectura sin que el reloj lo tome por un vaivén
    function pintarVoz() {
        lector.pintarVoz(texto.textDocument, raiz.voz.tramoInicio, raiz.voz.tramoFin)
        raiz.traerLaVoz()
    }
    function yDelTramo(posicion) {
        if (posicion < 0) return -1
        const r = texto.positionToRectangle(posicion)
        return columna.y + texto.y + r.y                      // en coordenadas del contenido
    }
    function traerLaVoz() {
        const y = raiz.yDelTramo(raiz.voz.tramoInicio)
        if (y < 0) return
        const alto = texto.positionToRectangle(raiz.voz.tramoInicio).height
        if (raiz.lector.enfoqueLineas > 0) {           // con el enfoque puesto, la frase va dentro de la banda
            raiz.desplazandoVoz = true
            raiz.contentY = Math.max(0, Math.min(raiz.contentHeight - raiz.height, y - raiz.bandaArriba))
            Qt.callLater(() => { raiz.desplazandoVoz = false })
            return
        }
        if (y >= raiz.contentY + raiz.height * 0.15 && y + alto <= raiz.contentY + raiz.height * 0.85) return
        raiz.desplazandoVoz = true
        raiz.contentY = Math.max(0, Math.min(raiz.contentHeight - raiz.height, y - raiz.height / 3))
        Qt.callLater(() => { raiz.desplazandoVoz = false })
    }

    Rectangle {               // el fondo de la hoja: el del tema o el del documento (papel, sepia)
        parent: raiz
        anchors.fill: parent
        z: -1
        color: raiz.lector.colorFondo !== "" ? raiz.lector.colorFondo : Kirigami.Theme.backgroundColor
    }
    property bool ubicada: false
    onContentYChanged: if (ubicada && !desplazandoVoz) vigia.restart()
    Component.onCompleted: Qt.callLater(() => { raiz.ubicada = true })
    Timer {
        id: vigia
        interval: 400
        onTriggered: { lector.fijarFraccionCapitulo(raiz.contentY / Math.max(1, raiz.contentHeight - raiz.height)); lector.actividad() }
    }
    Connections {
        target: voz
        function onTramoCambiado() { Qt.callLater(raiz.pintarVoz) }
    }
    Connections {
        target: lector
        function onRevisionChanged() { Qt.callLater(raiz.pintar) }
        function onAjustesCambiados() { Qt.callLater(raiz.pintar) }          // el interlineado se aplica sobre el documento
        function onMarcarFlujo(i, f) { Qt.callLater(() => texto.select(i, f)) }
        function onUnidadCambiada() { raiz.bandaManual = 0; Qt.callLater(raiz.pintar) }
        function onIrA(n, f) {
            if (lector.formato === "pdf") return
            Qt.callLater(() => { raiz.contentY = Math.max(0, f * texto.height - raiz.height / 3) })
        }
    }
    FontMetrics { id: medidas; font: texto.font }
    MenuGlosa { id: menuGlosa }

    // ------------------------------------------------- el enfoque de línea (Lector inmersivo): una, tres o cinco líneas
    // Dos velos (arriba y abajo de la banda) sobre la vista, no sobre el contenido: por eso cuelgan del padre y se
    // anclan a los bordes del Flickable, como la barra de desplazamiento. Su color lo da Python (`colorVelo`): en QML no
    // se escriben colores. Son rectángulos sin manejadores, así que no estorban a la selección ni a los clics.
    QtObject {
        id: banda
        readonly property int lineas: raiz.lector.enfoqueLineas
        readonly property real alto: medidas.height * Math.max(1, lineas) * raiz.lector.interlineado
        // La banda **empieza arriba** y baja a medida que se lee; no persigue al ratón (esa posición no descuenta el
        // desplazamiento y en un libro largo la clavaba al fondo). Se mueve con las flechas ↑↓, con los dos botones o
        // poniéndola de un clic donde se quiera; al llegar al borde es la hoja la que corre. Si la voz habla, es la
        // vista la que se mueve para dejar la frase dentro (`traerLaVoz`).
        readonly property real arriba: Math.max(0, Math.min(raiz.height - alto, raiz.bandaManual))
    }
    // se anima el desplazamiento de la banda, no la posición del velo: así la banda se desliza y el velo no se queda
    // atrás cuando se desplaza la hoja (el velo va pegado a `contentY`)
    property real bandaArriba: banda.arriba
    Behavior on bandaArriba { NumberAnimation { duration: Kirigami.Units.shortDuration; easing.type: Easing.OutCubic } }
    // dónde está la banda dentro de la vista; empieza arriba del todo y baja al leer
    property real bandaManual: 0
    // Una banda más abajo (o más arriba). Mientras quepa en la vista baja la banda; cuando toca el borde, es la hoja
    // la que corre y la banda se queda pegada a ese borde: así se lee de corrido sin perder de vista dónde se va.
    function pasarBanda(delta) {
        const paso = banda.alto
        const siguiente = raiz.bandaManual + delta * paso
        if (siguiente >= 0 && siguiente + paso <= raiz.height) {
            raiz.bandaManual = siguiente
            return
        }
        const tope = Math.max(0, raiz.contentHeight - raiz.height)
        raiz.contentY = Math.max(0, Math.min(tope, raiz.contentY + delta * paso))
        raiz.bandaManual = delta > 0 ? Math.max(0, raiz.height - paso) : 0
    }
    // poner la banda de un clic donde se quiera leer (en coordenadas de la vista)
    function ponerBandaEn(yContenido) {
        raiz.bandaManual = Math.max(0, Math.min(raiz.height - banda.alto, yContenido - raiz.contentY - banda.alto / 2))
    }
    // Las flechas con el enfoque puesto: ↑↓ mueven la banda, ←→ pasan de hoja. Vive una sola vez aquí y la llaman los
    // dos manejadores, porque el teclado llega a la vista o al texto según dónde se haya hecho clic.
    function flecha(ev) {
        if (lector.enfoqueLineas <= 0) return false          // sin enfoque, las flechas son las de siempre
        if (ev.key === Qt.Key_Down)       { raiz.pasarBanda(1);  return true }
        else if (ev.key === Qt.Key_Up)    { raiz.pasarBanda(-1); return true }
        else if (ev.key === Qt.Key_Right) { lector.paso(1);      return true }
        else if (ev.key === Qt.Key_Left)  { lector.paso(-1);     return true }
        return false
    }
    // El teclado sin pedir un clic: la vista nace con el foco, y al encender el enfoque se lo lleva el texto (que es
    // quien lo tiene en cuanto se selecciona un pasaje). Se mira el **valor** del enfoque, no `ajustesCambiados`, que
    // salta también al cambiar la letra: si no, «Aa» perdería el foco mientras se usa.
    focus: true
    Keys.onPressed: (ev) => { ev.accepted = raiz.flecha(ev) }
    property int enfoqueVivo: lector.enfoqueLineas
    onEnfoqueVivoChanged: if (enfoqueVivo > 0) texto.forceActiveFocus()
    Repeater {
        model: raiz.lector.enfoqueLineas > 0 ? [{ "signo": -1, "icono": "go-up" }, { "signo": 1, "icono": "go-down" }] : []
        delegate: QQC2.RoundButton {
            required property var modelData
            parent: raiz
            x: raiz.width - width - Kirigami.Units.largeSpacing
            y: raiz.contentY + (modelData.signo < 0 ? raiz.bandaArriba - height - Kirigami.Units.smallSpacing
                                                    : raiz.bandaArriba + banda.alto + Kirigami.Units.smallSpacing)
            z: 6
            icon.name: modelData.icono
            onClicked: raiz.pasarBanda(modelData.signo)
            Accessible.name: modelData.signo < 0 ? "Banda anterior" : "Banda siguiente"
            QQC2.ToolTip.text: Accessible.name
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        }
    }
    Rectangle {
        visible: raiz.lector.enfoqueLineas > 0
        x: 0
        width: raiz.width
        y: raiz.contentY                                      // el velo va con la vista, no con el texto
        height: raiz.bandaArriba
        z: 5
        color: raiz.lector.colorVelo
        opacity: 0.72
    }
    Rectangle {
        visible: raiz.lector.enfoqueLineas > 0
        x: 0
        width: raiz.width
        y: raiz.contentY + raiz.bandaArriba + banda.alto
        height: Math.max(0, raiz.height - raiz.bandaArriba - banda.alto)
        z: 5
        color: raiz.lector.colorVelo
        opacity: 0.72
    }

    ColumnLayout {
        id: columna
        x: Math.max(raiz.margen, (raiz.width - width) / 2)
        y: raiz.margen
        width: Math.min(raiz.width - raiz.margen * 2, medidas.averageCharacterWidth * lector.columna * 1.9)
        spacing: Kirigami.Units.largeSpacing

        QQC2.Label {
            text: lector.enTexto ? lector.lugar : lector.tituloCapitulo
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
            // el EPUB llega como HTML (negritas, listas, anclas de los nodos); la hoja de un PDF leída como texto llega
            // como texto llano, y así sus posiciones son **exactamente** las de `Pdf.fluida`, sin HTML en medio
            textFormat: lector.enTexto ? TextEdit.PlainText : TextEdit.RichText
            wrapMode: TextEdit.Wrap
            text: lector.enTexto ? lector.textoCapitulo : lector.htmlCapitulo
            color: lector.colorTexto !== "" ? lector.colorTexto : Kirigami.Theme.textColor
            selectionColor: Kirigami.Theme.highlightColor
            selectedTextColor: Kirigami.Theme.highlightedTextColor
            font.pointSize: lector.tamanoLetra
            onTextChanged: Qt.callLater(raiz.pintar)
            onSelectedTextChanged: elegido.restart()
            Keys.onPressed: (ev) => { ev.accepted = raiz.flecha(ev) }
            Accessible.name: lector.enTexto ? "Texto de la " + lector.lugar : "Texto del capítulo " + lector.tituloCapitulo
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
                    if (clave !== "") { menuGlosa.abrirPara(clave); return }
                    // sin resaltado debajo: con el enfoque puesto, el clic lleva la banda a ese renglón
                    if (lector.enfoqueLineas > 0) raiz.ponerBandaEn(columna.y + texto.y + punto.position.y)
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit
            QQC2.Button {
                text: lector.enTexto ? "Hoja anterior" : "Capítulo anterior"
                icon.name: "go-previous"
                flat: true
                visible: lector.unidad > 1
                onClicked: lector.paso(-1)
            }
            Item { Layout.fillWidth: true }
            QQC2.Button {
                text: lector.enTexto ? "Hoja siguiente" : "Capítulo siguiente"
                icon.name: "go-next"
                flat: true
                LayoutMirroring.enabled: true          // la flecha a la derecha del texto: hacia donde se va
                visible: lector.unidad < lector.unidades
                onClicked: lector.paso(1)
            }
        }
    }
}
