// LectorFlujo.qml — el EPUB que vuelve a fluir: un capítulo a la vez en un TextEdit de solo lectura, con la fuente, el
// tamaño, el interlineado, la columna y el fondo que elija quien lee en «Aa» (el papel y el sepia son colores del
// documento, como el blanco del PDF, y vienen de Python como dato). Las glosas las pinta Python sobre el mismo QTextDocument (`pintarFlujo`), sin
// recargar el texto; la selección (dos posiciones del documento) va a Python, que la vuelve xpointers y una cita. Un clic
// sobre un resaltado abre su menú (MenuGlosa).
//
// Lo del Lector inmersivo (decisiones §2.14): la frase que se lee en voz alta la tiñe `pintarVoz` sobre ese mismo
// QTextDocument; mientras la voz arrastra la vista, el vigía del reloj no mira (`desplazandoVoz`), porque ese
// desplazamiento no lo hizo quien lee. El enfoque de línea son dos velos sobre la vista (su color lo da Python) con una
// banda que, si la voz habla, va a la frase que suena y la vista la deja en el centro; si calla, la mueven las flechas.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Flickable {
    id: raiz
    objectName: "flujoTexto"              // por aquí lo halla el piloto de las pruebas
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
    // Dónde cae el pasaje que suena, en coordenadas del contenido (arriba y abajo), o nada si la voz calla. Se mide de
    // la primera a la última posición del tramo, no solo de la primera: una frase ocupa varios renglones.
    function tramoEnContenido() {
        const i = raiz.voz.tramoInicio, f = raiz.voz.tramoFin
        if (i < 0 || f <= i) return null
        const desvio = columna.y + texto.y
        const primera = texto.positionToRectangle(i), ultima = texto.positionToRectangle(f - 1)
        return { "arriba": desvio + primera.y, "abajo": desvio + ultima.y + ultima.height }
    }
    function traerLaVoz() {
        const tramo = raiz.tramoEnContenido()
        if (tramo === null) { raiz.altoVoz = 0; return }
        if (raiz.lector.enfoqueLineas > 0) {
            // Con el enfoque puesto, **la banda va a la frase** y la vista la deja en el centro. Mover solo la vista no
            // bastaba: al principio y al final de un capítulo (y en todo capítulo más corto que la ventana) ya no hay
            // adónde desplazarse, y la banda se quedaba arriba mientras la voz seguía bajando, debajo del velo.
            raiz.altoVoz = tramo.abajo - tramo.arriba         // la banda nunca tapa lo que se está diciendo
            const centro = Math.max(0, (raiz.height - banda.alto) / 2)
            const tope = Math.max(0, raiz.contentHeight - raiz.height)
            raiz.desplazandoVoz = true
            raiz.contentY = Math.max(0, Math.min(tope, tramo.arriba - centro))
            raiz.bandaManual = Math.max(0, Math.min(raiz.height - banda.alto, tramo.arriba - raiz.contentY))
            raiz.voz.fijarDondeLeo(raiz.voz.tramoInicio)      // si se calla aquí, «Leer» sigue por esta frase
            Qt.callLater(() => { raiz.desplazandoVoz = false })
            return
        }
        raiz.altoVoz = 0
        if (tramo.arriba >= raiz.contentY + raiz.height * 0.15 && tramo.abajo <= raiz.contentY + raiz.height * 0.85) return
        raiz.desplazandoVoz = true
        raiz.contentY = Math.max(0, Math.min(raiz.contentHeight - raiz.height, tramo.arriba - raiz.height / 3))
        Qt.callLater(() => { raiz.desplazandoVoz = false })
    }

    Rectangle {               // el fondo de la hoja: el del tema o el del documento (papel, sepia)
        parent: raiz
        anchors.fill: parent
        z: -1
        color: raiz.lector.colorFondo !== "" ? raiz.lector.colorFondo : Kirigami.Theme.backgroundColor
    }
    property bool ubicada: false
    // mientras el texto sigue a la hoja, su desplazamiento no es un gesto de quien lee: no se le contesta al papel
    property bool siguiendoLaHoja: false
    onContentYChanged: {
        if (ubicada && !desplazandoVoz) vigia.restart()
        if (lector.enParalelo && !siguiendoLaHoja) seguir.restart()
    }
    // Leyendo en paralelo, la hoja sigue al texto **dentro** de la misma hoja (decisiones §2.15): se avisa por dónde se
    // va —la banda si el enfoque está puesto, el primer tercio de la vista si no— y a qué altura cae, y Python traduce
    // eso al rectángulo impreso. Con un respiro de 50 ms, porque desplazarse dispara esto muchas veces por segundo.
    Timer { id: seguir; interval: 50; onTriggered: raiz.avisarALaHoja() }
    function avisarALaHoja() {
        if (!raiz.lector.enParalelo || raiz.height <= 0) return
        const yVista = raiz.lector.enfoqueLineas > 0 ? banda.arriba : raiz.height / 3
        const pos = texto.positionAt(1, raiz.contentY + yVista - columna.y - texto.y + 1)
        if (pos >= 0) raiz.lector.seguirTexto(pos, yVista / raiz.height)
    }
    // Y al revés (§2.15): se desplaza la pila de hojas y el texto va a lo que se está mirando. Si con ello se cambió
    // de hoja, el texto acaba de recargarse y su disposición aún no está hecha —`positionToRectangle` respondería por
    // el texto anterior—, así que la posición queda pendiente y se coloca cuando el TextEdit vuelve a medir
    // (`onContentHeightChanged`), igual que la frase que suena.
    property int renglonPendiente: -1
    property real alturaPendiente: 0
    function irAlRenglon(posicion, enLaVista) {
        raiz.renglonPendiente = posicion
        raiz.alturaPendiente = enLaVista
        Qt.callLater(raiz.colocarRenglon)
    }
    function colocarRenglon() {
        const pos = raiz.renglonPendiente
        if (pos < 0 || pos >= texto.length) return      // todavía no es el texto de esta hoja: se espera a que lo sea
        raiz.renglonPendiente = -1
        const tope = Math.max(0, raiz.contentHeight - raiz.height)
        const arriba = columna.y + texto.y + texto.positionToRectangle(pos).y
        raiz.siguiendoLaHoja = true
        raiz.contentY = Math.max(0, Math.min(tope, arriba - raiz.alturaPendiente * raiz.height))
        Qt.callLater(() => { raiz.siguiendoLaHoja = false })
    }
    Component.onCompleted: Qt.callLater(() => { raiz.ubicada = true; if (raiz.lector.enParalelo) seguir.restart() })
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
        function onSeguirEnTexto(posicion, enLaVista) { raiz.irAlRenglon(posicion, enLaVista) }
        function onUnidadCambiada() {
            raiz.bandaManual = 0
            Qt.callLater(raiz.pintar)
            if (raiz.lector.enParalelo) seguir.restart()   // cambió la hoja: el papel se pone al día
        }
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
        // Las líneas que pidió quien lee, o la frase que suena si es más alta: una banda de tres líneas sobre una frase
        // de cuatro dejaría bajo el velo parte de lo que se está diciendo. El **paso** de las flechas sigue siendo
        // `altoPedido`: si fuera el alto crecido, cada ↓ saltaría lo que midiera la frase y la banda caería en sitios
        // distintos cada vez.
        readonly property real altoPedido: medidas.height * Math.max(1, lineas) * raiz.lector.interlineado
        readonly property real alto: Math.min(raiz.height, Math.max(altoPedido, raiz.altoVoz))
        // La banda **empieza arriba** y baja a medida que se lee; no persigue al ratón (esa posición no descuenta el
        // desplazamiento y en un libro largo la clavaba al fondo). Se mueve con las flechas ↑↓, con los dos botones o
        // poniéndola de un clic donde se quiera; al llegar al borde es la hoja la que corre. Si la voz habla, la lleva
        // ella a la frase que suena (`traerLaVoz`).
        readonly property real arriba: Math.max(0, Math.min(raiz.height - alto, raiz.bandaManual))
    }
    // se anima el desplazamiento de la banda, no la posición del velo: así la banda se desliza y el velo no se queda
    // atrás cuando se desplaza la hoja (el velo va pegado a `contentY`)
    property real bandaArriba: banda.arriba
    Behavior on bandaArriba { NumberAnimation { duration: Kirigami.Units.shortDuration; easing.type: Easing.OutCubic } }
    // dónde está la banda dentro de la vista; empieza arriba del todo y baja al leer
    property real bandaManual: 0
    // el alto de la frase que suena, 0 si la voz calla: lo mide `traerLaVoz` y lo usa la banda para no taparla
    property real altoVoz: 0
    // Una banda más abajo (o más arriba). Se cuenta en el **contenido**: la banda avanza un paso de donde esté, y la
    // hoja corre solo lo justo para que siga viéndose. (Antes se movía la vista un paso *y además* se pegaba la banda
    // al borde, así que cerca del final de la hoja un solo ↓ la mandaba dos o tres renglones más lejos de la cuenta.)
    function pasarBanda(delta) {
        const paso = banda.altoPedido
        const tope = Math.max(0, raiz.contentHeight - raiz.height)
        const destino = raiz.contentY + raiz.bandaManual + delta * paso     // dónde queda la banda en el contenido
        const minimo = Math.max(0, Math.min(tope, destino + banda.alto - raiz.height))
        const maximo = Math.max(0, Math.min(tope, destino))
        raiz.contentY = Math.max(minimo, Math.min(maximo, raiz.contentY))
        raiz.bandaManual = Math.max(0, Math.min(raiz.height - banda.alto, destino - raiz.contentY))
        raiz.dondeLeo()
    }
    // poner la banda de un clic donde se quiera leer (en coordenadas de la vista)
    function ponerBandaEn(yContenido) {
        raiz.bandaManual = Math.max(0, Math.min(raiz.height - banda.alto, yContenido - raiz.contentY - banda.alto / 2))
        raiz.dondeLeo()
    }
    // **La banda es dónde se está leyendo**: cada vez que se mueve se lo dice a la voz, que arranca ahí («Leer» sin
    // selección) y, si ya está hablando, salta a esa frase. Lo dice la vista porque es la única que sabe qué renglón
    // tiene debajo la banda: la posición guardada del lector va por fracción y es del EPUB, así que en un PDF leído
    // como texto «Leer» arrancaba siempre en el principio de la hoja y la voz se iba por arriba con el enfoque abajo.
    function dondeLeo() {
        if (lector.enfoqueLineas <= 0) return
        const pos = texto.positionAt(1, raiz.contentY + banda.arriba - columna.y - texto.y + 1)
        if (pos < 0) return
        raiz.voz.fijarDondeLeo(pos)
        if (raiz.lector.enParalelo) seguir.restart()
        if (raiz.voz.hablando) raiz.voz.leerDesde(pos)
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
    // Los botones de la banda cuelgan de este contenedor, que va con la **vista**: el Flickable mete a sus hijos en
    // `contentItem`, que se mueve con el texto, y a esos hay que sumarles `contentY` —como a los velos— para que se
    // queden quietos en la pantalla; sin eso se iban fuera de la vista en cuanto se bajaba por la hoja. Reparentar un
    // solo Item, y no cada delegado, deja además que el Repeater ordene delegados que de verdad son hermanos.
    Item {
        objectName: "botonesBanda"      // por aquí los halla el piloto de las pruebas
        parent: raiz
        anchors.fill: parent
        z: 6
        Repeater {
            model: raiz.lector.enfoqueLineas > 0 ? [{ "signo": -1, "icono": "go-up" }, { "signo": 1, "icono": "go-down" }] : []
            delegate: QQC2.RoundButton {
                required property var modelData
                x: raiz.width - width - Kirigami.Units.gridUnit * 2   // apartados del carril de la barra
                y: modelData.signo < 0 ? raiz.bandaArriba - height - Kirigami.Units.smallSpacing
                                       : raiz.bandaArriba + banda.alto + Kirigami.Units.smallSpacing
                icon.name: modelData.icono
                onClicked: raiz.pasarBanda(modelData.signo)
                Accessible.name: modelData.signo < 0 ? "Banda anterior" : "Banda siguiente"
                QQC2.ToolTip.text: Accessible.name
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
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
            // El capítulo siguiente que encadena la voz (y la letra que se cambia mientras habla) rehacen la
            // disposición: hasta que no está hecha, `positionToRectangle` responde por la anterior y la banda caería
            // donde estaba la frase antes. `contentHeight` cambia **cuando ya está dispuesto**, así que se trae ahí.
            onContentHeightChanged: {
                if (raiz.voz.activa) Qt.callLater(raiz.traerLaVoz)
                if (raiz.renglonPendiente >= 0) Qt.callLater(raiz.colocarRenglon)
            }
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
