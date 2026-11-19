// Main.qml — Ñawinchay, el lector del ecosistema, sobre GuiComun.VentanaBase. Dos vistas (Ctrl+1 Biblioteca, Ctrl+2
// Lectura). La metáfora es el margen de las glosas: la hoja manda al centro; a su derecha, las glosas de todos los
// lectores; a la izquierda, el índice; abajo, la cinta de la lectura con el libro entero. Sin colores ni fuentes propios:
// todo de Kirigami.Theme (los colores de las intenciones son datos de cada anotación). Ninguna llamada al disco aquí:
// todo lo hacen los controladores de Python (studio.*); los avisos sin decisión van a las notificaciones de Plasma.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun
import "componentes"

VentanaBase {
    id: ventana

    readonly property var espacio: studio.espacio
    readonly property var lector: studio.lector
    readonly property var registro: studio.acciones

    title: (lector.abierto ? lector.titulo + " — " : "") + "Ñawinchay"
    acciones: registro
    tareas: studio.tareas
    consola: studio.consola
    descripcion: descripcionStudio
    autor: "Edison Achalma (@achalmed)"
    claveAjustes: "ventana-1"
    width: 1440
    height: 900

    function accion(nombre) { return registro.accion(nombre) }

    Connections {
        target: espacio
        function onAviso(texto, tipo) { ventana.mensajes.mostrar(texto, tipo) }
        function onPedir(nombre, datos) {
            switch (nombre) {
            case "abrir": elegir.abrir(""); break
            case "nota": dialogoNota.abrir(); break
            case "ir": dialogoIr.open(); break
            case "copiar": copiador.copiar(lector.pasajeConPagina()); break
            case "paleta": ventana.paleta.abrir(datos.texto || ""); break
            }
        }
    }

    header: QQC2.ToolBar {
        position: QQC2.ToolBar.Header
        contentItem: RowLayout {
            spacing: Kirigami.Units.smallSpacing
            QQC2.TabBar {
                currentIndex: espacio.indiceVista
                onCurrentIndexChanged: espacio.fijarVistaPorIndice(currentIndex)
                Repeater {
                    model: 2
                    delegate: QQC2.TabButton {
                        required property int index
                        readonly property var v: espacio.vistas[index]
                        text: v.texto
                        icon.name: v.icono
                        width: implicitWidth
                        enabled: index === 0 || lector.abierto
                        QQC2.ToolTip.text: "Ctrl+" + (index + 1)
                        QQC2.ToolTip.visible: hovered
                    }
                }
            }
            Item { Layout.fillWidth: true }
            QQC2.Label {
                visible: studio.estudio.textoCurso !== ""
                text: "Pasada " + studio.estudio.textoCurso
                color: Kirigami.Theme.highlightColor
                font.features: { "tnum": 1 }
                TapHandler { onTapped: { espacio.fijarPanel("pasadas"); espacio.fijarVista("lectura") } }
            }
            QQC2.Label {
                visible: lector.abierto && espacio.vista === "lectura"
                text: lector.lugar
                elide: Text.ElideRight
                Layout.maximumWidth: Kirigami.Units.gridUnit * 18
            }
            BotonAccion { accion: ventana.accion("archivo.abrir"); conTexto: ventana.width > Kirigami.Units.gridUnit * 40 }
            BotonAccion { accion: ventana.accion("base.simular"); visible: lector.abierto; conTexto: false }
            BotonAccion { accion: ventana.accion("base.volcar"); visible: lector.abierto && lector.pendiente; conTexto: ventana.width > Kirigami.Units.gridUnit * 40 }
            BotonAccion { accion: ventana.accion("ventana.paleta"); conTexto: false }
        }
    }

    StackLayout {
        anchors.fill: parent
        currentIndex: espacio.indiceVista
        Biblioteca {}
        Lectura { id: lectura }
    }

    footer: BarraEstado {
        resumen: espacio.resumen
        tareas: studio.tareas
    }

    ElegirArchivos {
        id: elegir
        titulo: "Abrir un libro"
        filtros: [{ nombre: "Libros y notas (PDF, EPUB, Markdown)", patrones: ["*.pdf", "*.epub", "*.md", "*.markdown"] }]
        onElegido: (ruta) => studio.biblioteca.abrirRuta(ruta)
    }

    DialogoNota { id: dialogoNota }
    DialogoFichar {}
    DialogoDefinicion {}
    DialogoIr { id: dialogoIr }

    // copiar al portapapeles sin tocar el disco: un TextEdit invisible
    TextEdit {
        id: copiador
        visible: false
        function copiar(t) {
            if (t === "") return
            text = t; selectAll(); copy(); text = ""
            ventana.mensajes.mostrar("Pasaje copiado con su página.", "pista")
        }
    }
}
