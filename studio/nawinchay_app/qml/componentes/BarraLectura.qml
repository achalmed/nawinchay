// BarraLectura.qml — la barra sobre la hoja (maqueta aprobada): «Ajustar al ancho» (PDF), «Buscar» (Ctrl+F) en el libro
// entero, «Aa» (EPUB y Markdown: fuente, tamaño, interlineado, columna y fondo) y la «Intención» con que resalta Ctrl+H.
// Debajo, al buscar: el campo, «n de N», el contexto del hallazgo y anterior / siguiente. El hallazgo queda seleccionado:
// se anota o se ficha en el acto.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    readonly property bool flujo: lector.formato !== "pdf"
    property bool buscando: false
    spacing: 0

    function abrirBusqueda() { raiz.buscando = true; Qt.callLater(() => campo.forceActiveFocus()) }

    RowLayout {
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing

        QQC2.ToolButton {
            icon.name: "view-sidetree"
            checkable: true
            checked: raiz.lector.verIndice
            onToggled: raiz.lector.fijarVerIndice(checked)
            QQC2.ToolTip.text: "Mostrar u ocultar el índice (F9)"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Mostrar u ocultar el índice"
        }
        // la vista del PDF: alejar, el zoom (al ancho, a la hoja entera o un porcentaje), acercar, una o dos hojas
        QQC2.ToolButton {
            visible: !raiz.flujo
            icon.name: "zoom-out"
            onClicked: studio.espacio.pedir("zoom", { paso: -1 })
            QQC2.ToolTip.text: "Alejar (Ctrl+menos)"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Alejar"
        }
        QQC2.ComboBox {
            id: zoom
            visible: !raiz.flujo
            readonly property var opciones: [{ texto: "Al ancho", valor: 0 }, { texto: "La hoja entera", valor: -1 },
                                             { texto: "50 %", valor: 0.5 }, { texto: "75 %", valor: 0.75 }, { texto: "100 %", valor: 1 },
                                             { texto: "125 %", valor: 1.25 }, { texto: "150 %", valor: 1.5 }, { texto: "200 %", valor: 2 },
                                             { texto: "300 %", valor: 3 }]
            model: opciones
            textRole: "texto"
            displayText: raiz.lector.zoom === 0 ? "Al ancho" : (raiz.lector.zoom < 0 ? "La hoja entera" : Math.round(raiz.lector.zoom * 100) + " %")
            currentIndex: { for (let i = 0; i < opciones.length; ++i) if (opciones[i].valor === raiz.lector.zoom) return i; return -1 }
            onActivated: (i) => raiz.lector.fijarZoom(opciones[i].valor)
            implicitWidth: Kirigami.Units.gridUnit * 7
            QQC2.ToolTip.text: "Zoom: al ancho, la hoja entera o un porcentaje (Ctrl+rueda)"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Zoom"
        }
        QQC2.ToolButton {
            visible: !raiz.flujo
            icon.name: "zoom-in"
            onClicked: studio.espacio.pedir("zoom", { paso: 1 })
            QQC2.ToolTip.text: "Acercar (Ctrl+más)"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Acercar"
        }
        QQC2.ToolButton {
            visible: !raiz.flujo
            text: raiz.lector.dobleHoja ? "Dos hojas" : "Una hoja"
            icon.name: raiz.lector.dobleHoja ? "view-dual-symbolic" : "view-pages-single"
            checkable: true
            checked: raiz.lector.dobleHoja
            display: raiz.width > Kirigami.Units.gridUnit * 44 ? QQC2.AbstractButton.TextBesideIcon : QQC2.AbstractButton.IconOnly
            onToggled: raiz.lector.fijarDobleHoja(checked)
            QQC2.ToolTip.text: "Una hoja o dos hojas lado a lado"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Una hoja o dos hojas"
        }
        QQC2.ToolButton {
            text: "Buscar"
            icon.name: "edit-find"
            checkable: true
            checked: raiz.buscando
            display: raiz.width > Kirigami.Units.gridUnit * 30 ? QQC2.AbstractButton.TextBesideIcon : QQC2.AbstractButton.IconOnly
            onClicked: { if (raiz.buscando) { raiz.buscando = false; raiz.lector.dejarDeBuscar() } else raiz.abrirBusqueda() }
            QQC2.ToolTip.text: "Buscar en el libro (Ctrl+F)"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Buscar en el libro"
        }
        QQC2.ToolButton {
            id: botonAa
            visible: raiz.flujo
            text: "Aa"
            onClicked: aa.open()
            QQC2.ToolTip.text: "Fuente, tamaño, interlineado, columna y fondo"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Ajustes de lectura"
            AjustesLectura { id: aa; objectName: "ajustesLectura"; y: botonAa.height }
        }
        Item { Layout.fillWidth: true }
        Rectangle {          // el color de la intención: un dato de la anotación, no de la ventana
            width: Kirigami.Units.smallSpacing * 2.5
            height: width
            radius: width / 2
            color: (raiz.lector.intenciones.find(x => x.clave === raiz.lector.intencion) || { color: Kirigami.Theme.highlightColor }).color
        }
        QQC2.Label { text: "Intención:"; opacity: 0.7; visible: raiz.width > Kirigami.Units.gridUnit * 24 }
        QQC2.ComboBox {
            model: raiz.lector.intenciones
            textRole: "texto"
            valueRole: "clave"
            currentIndex: { for (let i = 0; i < raiz.lector.intenciones.length; ++i) if (raiz.lector.intenciones[i].clave === raiz.lector.intencion) return i; return 0 }
            onActivated: raiz.lector.fijarIntencion(currentValue)
            QQC2.ToolTip.text: "La intención con que resalta Ctrl+H"
            QQC2.ToolTip.visible: hovered
            Accessible.name: "Intención para resaltar"
        }
        QQC2.ToolButton {
            icon.name: "view-right-new"
            checkable: true
            checked: raiz.lector.verMargen
            onToggled: raiz.lector.fijarVerMargen(checked)
            QQC2.ToolTip.text: "Mostrar u ocultar el margen (F8)"
            QQC2.ToolTip.visible: hovered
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
        }
        QQC2.ToolButton {
            icon.name: "go-down"
            enabled: raiz.lector.hallazgos.length > 1
            onClicked: raiz.lector.siguienteHallazgo(1)
            Accessible.name: "Hallazgo siguiente"
        }
        QQC2.Label {
            Layout.fillWidth: true
            elide: Text.ElideRight
            opacity: 0.7
            text: raiz.lector.hallazgo >= 0 && raiz.lector.hallazgo < raiz.lector.hallazgos.length
                  ? raiz.lector.hallazgos[raiz.lector.hallazgo].lugar + " · " + raiz.lector.hallazgos[raiz.lector.hallazgo].contexto : ""
        }
        QQC2.ToolButton {
            icon.name: "dialog-close"
            onClicked: { raiz.buscando = false; raiz.lector.dejarDeBuscar() }
            Accessible.name: "Dejar de buscar"
        }
    }
}
