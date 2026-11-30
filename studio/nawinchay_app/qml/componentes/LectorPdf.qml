// LectorPdf.qml — el PDF hoja tras hoja (o de a dos), pintado por QtPdf (PdfPageImage), con las glosas encima (cada
// rectángulo en fracciones de la hoja, del color de su intención: un dato de la anotación) y la selección.
// Seleccionar es como en cualquier lector: arrastrar marca el texto en vivo; doble clic, la palabra; triple clic, el
// párrafo. Un clic sobre un resaltado abre su menú (MenuGlosa). El zoom (al ancho, a la hoja entera o un factor) y una o
// dos hojas son de `studio.lector` (se recuerdan); la rueda desplaza y Ctrl+rueda acerca. El blanco del papel es del
// documento (PaginaQtPdf de gui-comun).
import QtQuick
import QtQuick.Pdf
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Item {
    id: raiz
    readonly property var lector: studio.lector
    readonly property bool doble: lector.dobleHoja
    readonly property int porFila: doble ? 2 : 1
    readonly property size hojaTipo: documento.pageCount > 0 ? documento.pagePointSize(0) : Qt.size(595, 842)
    readonly property real anchoUtil: hojas.width - Kirigami.Units.gridUnit * 2 - (doble ? Kirigami.Units.largeSpacing : 0)
    readonly property real escala: {
        if (lector.zoom > 0) return lector.zoom
        const alAncho = anchoUtil / (hojaTipo.width * porFila)
        if (lector.zoom < 0) return Math.max(0.15, Math.min(alAncho, (hojas.height - Kirigami.Units.largeSpacing * 2) / hojaTipo.height))
        return Math.min(3, Math.max(0.15, alAncho))
    }
    function filaDe(n) { return raiz.doble ? Math.floor((n - 1) / 2) : n - 1 }
    // al cambiar la escala (zoom, o el panel que termina de acomodarse) se vuelve a la hoja que se leía: si no, la vista
    // queda donde caía el desplazamiento anterior y el vigía la daba por leída
    onEscalaChanged: if (hojas.ubicada) ubicar.restart()
    property var volverA: null                 // lo que se miraba al pedir el zoom: se vuelve ahí cuando la escala cambia
    Timer {
        id: ubicar
        interval: 30
        onTriggered: {
            const sitio = raiz.volverA
            raiz.volverA = null
            // acercando con la rueda se vuelve al renglón que se miraba; si no (el panel que se acomoda), al
            // principio de la hoja, que es donde la dejó quien la abrió
            if (sitio && sitio.hoja === lector.hoja)
                raiz.colocarALaAltura(sitio.dentro, 1 / 3)
            else
                hojas.positionViewAtIndex(Math.max(0, raiz.filaDe(lector.hoja)), ListView.Beginning)
        }
    }
    // la mesa sobre la que está el papel: apenas más oscura (o más clara) que la vista, para que la hoja blanca se lea
    // como papel en claro y no deslumbre en oscuro
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property color mesa: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, oscuro ? 0.03 : 0.07)
    Rectangle { anchors.fill: parent; color: raiz.mesa }

    function acercar(factor) { lector.fijarZoom(Math.max(0.25, Math.min(5, raiz.escala * factor))) }

    PdfDocument { id: documento; source: lector.rutaUrl }
    MenuGlosa { id: menuGlosa; objectName: "menuGlosa" }

    // ir a una hoja: si el PDF aún no tiene esa hoja en la lista (QtPdf la carga después, y con la máquina cargada tarda),
    // queda pendiente y se va cuando llegan las hojas; mientras, el desplazamiento no cuenta como lectura. Antes se pedía
    // a una lista vacía: la vista se quedaba en la hoja 1 y el vigía daba por leída esa en lugar de la guardada.
    // Ya en la lista, la hoja queda anclada mientras la vista se asienta (las hojas toman su alto y la escala el ancho del
    // panel): cada cambio de alto la vuelve a colocar y el vigía no cuenta ese vaivén; antes la vista volvía arriba y la
    // hoja guardada se perdía.
    property int hojaPendiente: 0
    property real fraccionPendiente: 0
    property int hojaAnclada: 0
    property real fraccionAnclada: 0
    property double anclaDesde: 0              // cuándo se puso el ancla, para no sostenerla sin fin
    readonly property int anclaMaxima: 2500    // ms: pasado este rato la vista se queda donde esté, medida o no
    readonly property real pasoRueda: 0.25     // de la vista, por muesca de la rueda
    // Soltar el ancla es lo primero que hace cualquier gesto de quien lee: desde ahí manda él, no la hoja guardada
    // ni la que estaba esperando a que QtPdf midiera sus hojas.
    function soltarAncla() {
        raiz.hojaAnclada = 0
        raiz.hojaPendiente = 0
        asentar.stop()
        hojas.ubicada = true
    }
    function colocar(n, f) {
        hojas.positionViewAtIndex(Math.max(0, raiz.filaDe(n)), ListView.Beginning)
        if (f > 0) hojas.contentY += Math.max(0, f * documento.pagePointSize(n - 1).height * raiz.escala - Kirigami.Units.gridUnit * 3)
    }
    // Leyendo en paralelo, el texto dice por dónde va y la hoja se coloca para dejar ese renglón a la misma altura de la
    // vista. El alto de la fila **es** el del papel (el delegado mide lo que la hoja), así que la cuenta es exacta.
    Connections {
        target: lector
        function onSeguirEnHoja(enLaHoja, enLaVista) { raiz.colocarALaAltura(enLaHoja, enLaVista) }
    }
    function colocarALaAltura(enLaHoja, enLaVista) {
        const fila = Math.max(0, raiz.filaDe(lector.hoja))
        if (fila >= hojas.count || documento.pageCount <= 0) return
        hojas.positionViewAtIndex(fila, ListView.Beginning)
        hojas.contentY += enLaHoja * documento.pagePointSize(lector.hoja - 1).height * raiz.escala - enLaVista * hojas.height
    }
    // Qué hoja y qué punto de ella se están mirando, con la misma referencia que el vigía (el primer tercio de la
    // vista). Lo pregunta el zoom antes de cambiar la escala, para volver a lo que se estaba leyendo.
    function miraAhora() {
        const yRef = hojas.contentY + hojas.height / 3
        const fila = hojas.indexAt(hojas.contentX + hojas.width / 2, yRef)
        const papel = fila >= 0 ? hojas.itemAtIndex(fila) : null
        if (!papel || papel.height <= 0)
            return null
        return { "hoja": fila * raiz.porFila + 1, "dentro": (yRef - papel.y) / papel.height }
    }
    function ir(n, f) {
        const fila = Math.max(0, raiz.filaDe(n))
        if (fila >= hojas.count) {
            raiz.hojaPendiente = Math.max(1, n); raiz.fraccionPendiente = f; hojas.ubicada = false
            return
        }
        raiz.hojaPendiente = 0
        raiz.hojaAnclada = Math.max(1, n); raiz.fraccionAnclada = f; raiz.anclaDesde = Date.now()
        raiz.colocar(n, f)
        asentar.restart()
        hojas.ubicada = true
    }
    Timer {
        id: asentar
        interval: 400
        onTriggered: raiz.hojaAnclada = 0          // asentada: desde aquí, desplazarse es leer
    }

    Connections {
        target: lector
        function onIrA(n, f) {
            if (lector.formato !== "pdf") return
            raiz.ir(n, f)
        }
    }
    Connections {
        target: studio.espacio
        function onPedir(nombre, datos) {
            if (lector.formato !== "pdf") return
            if (nombre === "ajustar") lector.fijarZoom(0)
            if (nombre === "zoom") raiz.acercar(datos.paso > 0 ? 1.15 : 1 / 1.15)
        }
    }

    ListView {
        id: hojas
        objectName: "hojasPdf"            // por aquí lo halla el piloto de las pruebas
        anchors.fill: parent
        model: Math.ceil(documento.pageCount / raiz.porFila)
        spacing: Kirigami.Units.largeSpacing
        clip: true
        cacheBuffer: height
        topMargin: Kirigami.Units.largeSpacing
        bottomMargin: Kirigami.Units.largeSpacing
        boundsBehavior: Flickable.StopAtBounds
        // la barra, fuera de la franja con que el borde del margen recoge el ratón (6 px a cada lado de su raya, 12 si ya
        // está bajo el cursor: qqc2-desktop-style); pegada a él, arrastrar la barra también cambiaba el ancho del margen
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {
            parent: hojas.parent
            anchors.top: hojas.top
            anchors.bottom: hojas.bottom
            anchors.right: hojas.right
            anchors.rightMargin: 14
        }
        QQC2.ScrollBar.horizontal: QQC2.ScrollBar {}
        contentWidth: Math.max(width, raiz.hojaTipo.width * raiz.escala * raiz.porFila + Kirigami.Units.gridUnit * 2)
        flickableDirection: Flickable.AutoFlickDirection

        property bool ubicada: false            // hasta ubicarse donde quedó, el desplazamiento no cuenta como lectura
        onDraggingChanged: if (dragging) raiz.soltarAncla()      // arrastrar la hoja también es un gesto de quien lee
        onContentYChanged: if (ubicada && raiz.hojaAnclada === 0) vigia.restart()
        // Mientras la vista se asienta, cada cambio de alto la vuelve a colocar; pero el plazo se cuenta **desde que
        // se ancló**, no desde la última medida. Reiniciarlo en cada medida parecía prudente y en un libro largo
        // dejaba el ancla puesta para siempre —QtPdf va midiendo hojas sin parar—, así que la rueda movía la hoja y
        // la medida siguiente la devolvía a su sitio: 72 px la primera muesca y ni uno más (108 hojas, medido).
        onContentHeightChanged: {
            if (raiz.hojaAnclada <= 0)
                return
            raiz.colocar(raiz.hojaAnclada, raiz.fraccionAnclada)
            if (Date.now() - raiz.anclaDesde < raiz.anclaMaxima)
                asentar.restart()
        }
        Timer {
            id: vigia
            interval: 250
            onTriggered: {
                // Qué hoja queda a la altura de referencia (el primer tercio de la vista). Leyendo en paralelo se
                // avisa además por dónde va **dentro** de esa hoja, para que el texto se ponga en ese renglón: manda
                // la vista que recibe el gesto, y Python hace callar a la otra mientras tanto (§2.15).
                const yRef = hojas.contentY + hojas.height / 3
                const fila = hojas.indexAt(hojas.contentX + hojas.width / 2, yRef)
                if (fila >= 0) {
                    const n = fila * raiz.porFila + 1
                    const papel = lector.enParalelo ? hojas.itemAtIndex(fila) : null
                    if (papel && papel.height > 0) lector.seguirHoja(n, (yRef - papel.y) / papel.height, 1 / 3)
                    else lector.fijarHoja(n)
                }
                lector.actividad()                 // desplazarse dentro de la hoja también es leer (el reloj, con su tope)
            }
        }
        Component.onCompleted: Qt.callLater(() => raiz.ir(lector.hoja, 0))
        onCountChanged: if (raiz.hojaPendiente > 0) Qt.callLater(() => { if (raiz.hojaPendiente > 0) raiz.ir(raiz.hojaPendiente, raiz.fraccionPendiente) })

        // La rueda se atiende aquí, antes que el Flickable, y se le da por atendida (`accepted`). Con Ctrl, el
        // Flickable la tomaba **además** del zoom y desplazaba 72 px por muesca mientras se acercaba, que es por
        // donde se veía que «el zoom con Ctrl no va». Sin modificador, su paso propio era ese mismo 10 % de la vista:
        // al lado de Okular, arrastrarse. El desplazamiento fino del trackpad (`pixelDelta`) se le deja a él, que es
        // quien sabe hacerlo suave.
        WheelHandler {
            acceptedModifiers: Qt.ControlModifier
            onWheel: (e) => {
                raiz.soltarAncla()
                raiz.volverA = raiz.miraAhora()
                raiz.acercar(e.angleDelta.y > 0 ? 1.1 : 1 / 1.1)
                e.accepted = true
            }
        }
        WheelHandler {
            acceptedModifiers: Qt.NoModifier
            onWheel: (e) => {
                if (e.pixelDelta.y !== 0) {
                    e.accepted = false
                    return
                }
                raiz.soltarAncla()
                const arriba = hojas.originY - hojas.topMargin
                const abajo = Math.max(arriba, hojas.originY + hojas.contentHeight + hojas.bottomMargin - hojas.height)
                const paso = hojas.height * raiz.pasoRueda * (e.angleDelta.y / 120)
                hojas.contentY = Math.max(arriba, Math.min(abajo, hojas.contentY - paso))
                e.accepted = true
            }
        }

        delegate: Item {
            id: fila
            required property int index
            width: Math.max(hojas.width, filaHojas.width)
            height: filaHojas.height
            Row {
                id: filaHojas
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: Kirigami.Units.largeSpacing
                Repeater {
                    model: raiz.porFila
                    delegate: HojaPdf {
                        required property int index
                        numero: fila.index * raiz.porFila + index + 1
                        visible: numero <= documento.pageCount
                    }
                }
            }
        }
    }

    // la hoja: papel sobre la mesa, con la sombra del tema (más honda en oscuro). Como PaginaQtPdf de gui-comun (que no
    // se exporta en su qmldir): QtPdf pinta la página sin fondo y devuelve currentFrame a 0 al cargar; el papel blanco es
    // del documento y el fotograma se fija a mano
    component HojaPdf: Kirigami.ShadowedRectangle {
        id: papel
        property int numero: 1
        objectName: "hoja" + numero
        readonly property size tam: numero <= documento.pageCount ? documento.pagePointSize(numero - 1) : raiz.hojaTipo
        width: tam.width * raiz.escala
        height: tam.height * raiz.escala
        color: "white"
        border.width: 1
        border.color: Qt.alpha(Qt.darker(raiz.mesa, 2), raiz.oscuro ? 0.5 : 0.18)
        shadow.size: Kirigami.Units.largeSpacing * 1.5
        shadow.yOffset: Kirigami.Units.smallSpacing / 2
        shadow.color: Qt.alpha(Qt.darker(raiz.mesa, raiz.oscuro ? 3 : 2.2), raiz.oscuro ? 0.7 : 0.28)

        PdfPageImage {
            id: imagen
            function fijar() { if (currentFrame !== papel.numero - 1) currentFrame = papel.numero - 1 }
            anchors.fill: parent
            document: documento
            currentFrame: papel.numero - 1
            onStatusChanged: fijar()
            onDocumentChanged: fijar()
            Component.onCompleted: fijar()
            asynchronous: true
            sourceSize.width: papel.width * Screen.devicePixelRatio * 1.5
            sourceSize.height: papel.height * Screen.devicePixelRatio * 1.5
        }

        // las glosas de esta hoja (de todos los lectores)
        Repeater {
            model: { raiz.lector.revision; return raiz.lector.rectsDeHoja(papel.numero) }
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
        // la selección en curso, que crece mientras se arrastra
        Repeater {
            model: raiz.lector.seleccionHoja === papel.numero ? raiz.lector.seleccionRects : []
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

        MouseArea {
            id: raton
            anchors.fill: parent
            preventStealing: true
            cursorShape: Qt.IBeamCursor
            property point inicio
            property point fin
            property bool arrastrando: false
            property int clics: 0                   // 1, 2 (la palabra) o 3 (el párrafo): se cuentan aquí, por tiempo y distancia
            property real ultimoClic: 0
            property point puntoClic

            function seleccionar() {
                raiz.lector.seleccionarPdf(papel.numero, inicio.x / raiz.escala, inicio.y / raiz.escala, fin.x / raiz.escala, fin.y / raiz.escala)
            }
            Timer { id: enVivo; interval: 60; onTriggered: raton.seleccionar() }
            Timer {
                id: unClic                      // un clic: se espera al segundo antes de abrir el menú del resaltado
                interval: 280
                onTriggered: {
                    const clave = raiz.lector.glosaEnPdf(papel.numero, raton.inicio.x / papel.width, raton.inicio.y / papel.height)
                    if (clave !== "") menuGlosa.abrirPara(clave)
                    else raiz.lector.limpiarSeleccion()
                }
            }

            onPressed: (m) => {
                const ahora = Date.now()
                const cerca = Math.abs(m.x - puntoClic.x) < 6 && Math.abs(m.y - puntoClic.y) < 6
                clics = (ahora - ultimoClic < 450 && cerca) ? Math.min(3, clics + 1) : 1
                ultimoClic = ahora
                puntoClic = Qt.point(m.x, m.y)
                inicio = Qt.point(m.x, m.y); fin = inicio; arrastrando = false
                if (clics === 2) { unClic.stop(); raiz.lector.seleccionarPalabraPdf(papel.numero, m.x / raiz.escala, m.y / raiz.escala) }
                if (clics === 3) { unClic.stop(); raiz.lector.seleccionarParrafoPdf(papel.numero, m.x / raiz.escala, m.y / raiz.escala) }
            }
            onPositionChanged: (m) => {
                if (clics > 1) return
                fin = Qt.point(m.x, m.y)
                if (!arrastrando && (Math.abs(fin.x - inicio.x) > 3 || Math.abs(fin.y - inicio.y) > 3)) arrastrando = true
                if (arrastrando && !enVivo.running) enVivo.start()
            }
            onReleased: (m) => {
                if (clics > 1) return                  // la palabra o el párrafo ya quedaron elegidos
                fin = Qt.point(m.x, m.y)
                if (arrastrando) { enVivo.stop(); seleccionar(); arrastrando = false; clics = 0; return }
                unClic.restart()
            }
        }
    }
}
