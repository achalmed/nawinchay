// BarraLectura.qml — la barra sobre la hoja (maqueta aprobada): «Ajustar al ancho» (PDF), «Buscar» (Ctrl+F) en el libro
// entero, «Aa» (EPUB y Markdown: fuente, tamaño, interlineado, columna y fondo) y la «Intención» con que resalta Ctrl+H.
// Debajo, al buscar: el campo, «n de N», el contexto del hallazgo y anterior / siguiente. El hallazgo queda seleccionado:
// se anota o se ficha en el acto.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    readonly property var voz: studio.voz
    readonly property bool flujo: lector.formato !== "pdf" || lector.enTexto   // hay texto corrido a la vista
    property bool buscando: false
    // a ancho de celular, la barra se queda con lo esencial (el índice y el margen viven en cajones, el zoom con los dedos)
    readonly property bool estrecha: width < Kirigami.Units.gridUnit * 34
    readonly property bool angosta: width < Kirigami.Units.gridUnit * 44
    spacing: 0
    Layout.minimumWidth: 0

    function abrirBusqueda() { raiz.buscando = true; Qt.callLater(() => campo.forceActiveFocus()) }

    RowLayout {
        Layout.fillWidth: true
        // el mismo alto que las cabeceras del índice y del margen: las tres columnas comparten una línea
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.5
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing

        // mostrar u ocultar el índice: una opción teñida mientras está a la vista (no un bloque del acento)
        OpcionColor {
            visible: !raiz.estrecha
            icon.name: "view-sidetree"
            elegida: raiz.lector.verIndice
            onClicked: raiz.lector.fijarVerIndice(!raiz.lector.verIndice)
            descripcion: "Mostrar u ocultar el índice"
            atajo: "F9"
            Accessible.name: "Mostrar u ocultar el índice"
        }
        // la vista del PDF: alejar, el zoom (al ancho, a la hoja entera o un porcentaje), acercar, una o dos hojas
        GrupoOpciones {
            visible: !raiz.flujo && !raiz.estrecha
            titulo: "Zoom"
            QQC2.ToolButton {
                icon.name: "list-remove"
                onClicked: studio.espacio.pedir("zoom", { paso: -1 })
                QQC2.ToolTip.text: "Alejar (Ctrl+menos)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Alejar"
            }
            QQC2.ComboBox {
                id: zoom
                readonly property var opciones: [{ texto: "Al ancho", valor: 0 }, { texto: "La hoja entera", valor: -1 },
                                                 { texto: "50 %", valor: 0.5 }, { texto: "75 %", valor: 0.75 }, { texto: "100 %", valor: 1 },
                                                 { texto: "125 %", valor: 1.25 }, { texto: "150 %", valor: 1.5 }, { texto: "200 %", valor: 2 },
                                                 { texto: "300 %", valor: 3 }]
                flat: true
                model: opciones
                textRole: "texto"
                displayText: raiz.lector.zoom === 0 ? "Al ancho" : (raiz.lector.zoom < 0 ? "La hoja entera" : Math.round(raiz.lector.zoom * 100) + " %")
                currentIndex: { for (let i = 0; i < opciones.length; ++i) if (opciones[i].valor === raiz.lector.zoom) return i; return -1 }
                onActivated: (i) => raiz.lector.fijarZoom(opciones[i].valor)
                implicitWidth: Kirigami.Units.gridUnit * 7
                QQC2.ToolTip.text: "Zoom: al ancho, la hoja entera o un porcentaje (Ctrl+rueda)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Zoom"
            }
            QQC2.ToolButton {
                icon.name: "list-add"
                onClicked: studio.espacio.pedir("zoom", { paso: 1 })
                QQC2.ToolTip.text: "Acercar (Ctrl+más)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Acercar"
            }
        }
        // la hoja tal cual o su texto corrido: el mismo PDF, leído de dos maneras (decisiones §2.15). No convierte nada
        // ni toca el archivo; lo que se anota en una vista se ve en la otra, porque el anclaje es el mismo.
        SelectorSegmentado {
            visible: raiz.lector.formato === "pdf"
            titulo: "Cómo se lee"
            compacto: raiz.angosta
            opciones: [{ clave: "hoja", texto: "Hoja", icono: "view-pages-single", descripcion: "La hoja del PDF tal como está impresa" },
                       { clave: "texto", texto: "Texto", icono: "view-list-text", descripcion: "La hoja como texto que fluye: «Aa», voz y enfoque de línea" },
                       { clave: "paralelo", texto: "Ambas", icono: "view-split-left-right",
                         descripcion: "Las dos lado a lado: se lee por el texto y se mira la hoja, que es por donde se cita" }]
            actual: raiz.lector.vistaPdf
            onElegida: (clave) => raiz.lector.fijarVistaPdf(clave)
        }
        SelectorSegmentado {
            visible: raiz.lector.enHoja && !raiz.lector.enParalelo && !raiz.estrecha   // en paralelo no cabe una hoja doble
            titulo: "Hojas a la vista"
            compacto: raiz.angosta
            opciones: [{ clave: "una", texto: "Una", icono: "view-pages-single", descripcion: "Una hoja a la vez" },
                       { clave: "dos", texto: "Dos", icono: "view-dual-symbolic", descripcion: "Dos hojas lado a lado" }]
            actual: raiz.lector.dobleHoja ? "dos" : "una"
            onElegida: (clave) => raiz.lector.fijarDobleHoja(clave === "dos")
        }
        OpcionColor {
            text: raiz.angosta ? "" : "Buscar"
            icon.name: "edit-find"
            elegida: raiz.buscando
            descripcion: "Buscar en el libro"
            atajo: "Ctrl+F"
            onClicked: { if (raiz.buscando) { raiz.buscando = false; raiz.lector.dejarDeBuscar() } else raiz.abrirBusqueda() }
            Accessible.name: "Buscar en el libro"
        }
        OpcionColor {
            id: botonAa
            visible: raiz.flujo
            text: "Aa"
            elegida: aa.visible
            descripcion: "Fuente, tamaño, interlineado, espaciado, columna, fondo y enfoque de línea"
            onClicked: aa.open()
            Accessible.name: "Ajustes de lectura"
            AjustesLectura { id: aa; objectName: "ajustesLectura"; y: botonAa.height + Kirigami.Units.smallSpacing }
        }
        // leer en voz alta, frase a frase (el pasaje que suena queda resaltado): solo en un libro de flujo y con motor
        GrupoOpciones {
            visible: raiz.voz.utilizable && !raiz.estrecha
            titulo: "Voz"
            QQC2.ToolButton {
                icon.name: "media-skip-backward"
                enabled: raiz.voz.activa
                onClicked: raiz.voz.saltar(-1)
                QQC2.ToolTip.text: "Frase anterior (Ctrl+Mayús+Re Pág)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Frase anterior"
            }
            QQC2.ToolButton {
                icon.name: raiz.voz.hablando ? "media-playback-pause" : "media-playback-start"
                onClicked: raiz.voz.alternar()
                QQC2.ToolTip.text: raiz.voz.hablando ? "Pausar la voz (F7)" : "Leer en voz alta desde aquí (F7)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: raiz.voz.hablando ? "Pausar la voz" : "Leer en voz alta"
            }
            QQC2.ToolButton {
                icon.name: "media-skip-forward"
                enabled: raiz.voz.activa
                onClicked: raiz.voz.saltar(1)
                QQC2.ToolTip.text: "Frase siguiente (Ctrl+Mayús+Av Pág)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Frase siguiente"
            }
            QQC2.ToolButton {
                icon.name: "media-playback-stop"
                enabled: raiz.voz.activa
                onClicked: raiz.voz.detener()
                QQC2.ToolTip.text: "Callar la voz (Mayús+F7)"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Callar la voz"
            }
        }
        // los ajustes de la voz, en su flotante (el motor ofrece más de cien voces); en el celular, el botón de leer
        OpcionColor {
            id: botonVoz
            visible: raiz.voz.utilizable
            icon.name: raiz.estrecha && raiz.voz.hablando ? "media-playback-pause" : "audio-speakers-symbolic"
            elegida: raiz.voz.activa || ajustesVoz.visible
            descripcion: raiz.estrecha ? "Leer en voz alta" : "La voz, la velocidad y los capítulos"
            atajo: raiz.estrecha ? "F7" : ""
            onClicked: raiz.estrecha ? raiz.voz.alternar() : ajustesVoz.open()
            Accessible.name: raiz.estrecha ? "Leer en voz alta" : "Ajustes de la voz"
            AjustesVoz { id: ajustesVoz; objectName: "ajustesVoz"; y: botonVoz.height + Kirigami.Units.smallSpacing }
        }
        // por dónde va la voz: «frase 12 de 84»
        QQC2.Label {
            visible: raiz.voz.activa && !raiz.angosta
            text: raiz.voz.cuenta
            opacity: 0.7
            font.features: { "tnum": 1 }
        }
        Item { Layout.fillWidth: true }
        QQC2.Label { text: "Intención"; opacity: 0.7; visible: !raiz.angosta }
        // la intención con que resalta Ctrl+H: su punto de color (un dato de la anotación) y su nombre
        Rectangle {
            readonly property var actual: raiz.lector.intenciones.find(x => x.clave === raiz.lector.intencion) || null
            implicitWidth: Kirigami.Units.smallSpacing * 2.5
            implicitHeight: implicitWidth
            radius: width / 2
            color: actual ? actual.color : Kirigami.Theme.highlightColor
            border.width: 1
            border.color: Kirigami.ColorUtils.linearInterpolation(color, Kirigami.Theme.textColor, 0.3)
        }
        QQC2.ComboBox {
            flat: true
            model: raiz.lector.intenciones
            textRole: "texto"
            valueRole: "clave"
            implicitWidth: Kirigami.Units.gridUnit * (raiz.estrecha ? 6 : 7)
            currentIndex: { for (let i = 0; i < raiz.lector.intenciones.length; ++i) if (raiz.lector.intenciones[i].clave === raiz.lector.intencion) return i; return 0 }
            onActivated: raiz.lector.fijarIntencion(currentValue)
            QQC2.ToolTip.text: "La intención con que resalta Ctrl+H"
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            Accessible.name: "Intención para resaltar"
        }
        OpcionColor {
            visible: !raiz.estrecha
            icon.name: "view-right-new"
            elegida: raiz.lector.verMargen
            onClicked: raiz.lector.fijarVerMargen(!raiz.lector.verMargen)
            descripcion: "Mostrar u ocultar el margen"
            atajo: "F8"
            Accessible.name: "Mostrar u ocultar el margen"
        }
    }

    // ---------------------------------------------------------------- buscar en el libro
    RowLayout {
        visible: raiz.buscando
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing
        Kirigami.SearchField {
            id: campo
            Layout.fillWidth: true
            Layout.maximumWidth: Kirigami.Units.gridUnit * 18
            placeholderText: "Buscar en el libro"
            autoAccept: false
            onAccepted: {
                if (text === raiz.lector.buscado && raiz.lector.hallazgos.length > 0) raiz.lector.siguienteHallazgo(1)
                else raiz.lector.buscarEnLibro(text)
            }
            Keys.onEscapePressed: { raiz.buscando = false; raiz.lector.dejarDeBuscar() }
            Accessible.name: "Buscar en el libro"
        }
        QQC2.Label {
            text: raiz.lector.hallazgos.length > 0 ? (raiz.lector.hallazgo + 1) + " de " + raiz.lector.hallazgos.length
                  : (raiz.lector.buscado !== "" ? "sin resultados" : "")
            opacity: 0.7
            font.features: { "tnum": 1 }
        }
        QQC2.ToolButton {
            icon.name: "go-up"
            enabled: raiz.lector.hallazgos.length > 1
            onClicked: raiz.lector.siguienteHallazgo(-1)
            Accessible.name: "Hallazgo anterior"
            QQC2.ToolTip.text: Accessible.name
            QQC2.ToolTip.visible: hovered
        }
        QQC2.ToolButton {
            icon.name: "go-down"
            enabled: raiz.lector.hallazgos.length > 1
            onClicked: raiz.lector.siguienteHallazgo(1)
            Accessible.name: "Hallazgo siguiente"
            QQC2.ToolTip.text: Accessible.name
            QQC2.ToolTip.visible: hovered
        }
        QQC2.Label {
            Layout.fillWidth: true
            elide: Text.ElideRight
            opacity: 0.7
            visible: !raiz.estrecha
            text: raiz.lector.hallazgo >= 0 && raiz.lector.hallazgo < raiz.lector.hallazgos.length
                  ? raiz.lector.hallazgos[raiz.lector.hallazgo].lugar + " · " + raiz.lector.hallazgos[raiz.lector.hallazgo].contexto : ""
        }
        BotonCierre {
            text: "Dejar de buscar (Esc)"
            onClicked: { raiz.buscando = false; raiz.lector.dejarDeBuscar() }
        }
    }
}
