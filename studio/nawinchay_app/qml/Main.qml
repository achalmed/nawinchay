// Main.qml — Ñawinchay, el lector del ecosistema, sobre GuiComun.VentanaBase. Dos vistas (Ctrl+1 Biblioteca, Ctrl+2
// Lectura); a ancho de celular, abajo, la barra de la maqueta: Biblioteca, Leer, Glosas, Pasadas y Repaso. La metáfora es el margen de las glosas: la hoja manda al centro; a su derecha, las glosas de todos los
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
    readonly property bool angosto: width < Kirigami.Units.gridUnit * 46
    readonly property var lectura: cargaLectura.item      // armada con el primer libro; antes, nada

    title: (lector.abierto ? lector.titulo + " — " : "") + "Ñawinchay"
    acciones: registro
    tareas: studio.tareas
    consola: studio.consola
    descripcion: descripcionStudio
    autor: "Edison Achalma (@achalmed)"
    claveAjustes: "ventana-1"
    // la ventana baja hasta el ancho de un celular: hay una distribución para él (la barra de abajo, el margen en un cajón)
    minimumWidth: Kirigami.Units.gridUnit * 20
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
            case "mesa": dialogoMesa.abrir(""); break
            case "ir": dialogoIr.open(); break
            case "copiar": copiador.copiar(lector.pasajeConPagina()); break
            case "paleta": ventana.paleta.abrir(datos.texto || ""); break
            case "panel": if (ventana.lectura) ventana.lectura.verPanel(); break
            case "buscar": espacio.fijarVista("lectura"); if (ventana.lectura) ventana.lectura.buscar(); break
            }
        }
    }

    header: QQC2.ToolBar {
        position: QQC2.ToolBar.Header
        contentItem: RowLayout {
            spacing: Kirigami.Units.smallSpacing
            // Biblioteca · Lectura: un selector segmentado (la Lectura, solo con un libro abierto)
            SelectorSegmentado {
                titulo: "Vista"
                visible: !ventana.angosto
                opciones: espacio.vistas.map((v, i) => ({ clave: v.nombre, texto: v.texto, icono: v.icono, atajo: "Ctrl+" + (i + 1),
                                                         visible: i === 0 || lector.abierto }))
                actual: espacio.vista
                onElegida: (clave) => espacio.fijarVista(clave)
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
            // el libro abierto, fuera de aquí: su carpeta en Dolphin y los otros lectores (2026-11-20, pedido del autor)
            QQC2.ToolButton {
                id: botonFuera
                visible: lector.abierto
                icon.name: "document-open-folder"
                text: "Abrir con"
                display: ventana.width > Kirigami.Units.gridUnit * 40 ? QQC2.AbstractButton.TextBesideIcon : QQC2.AbstractButton.IconOnly
                down: menuFuera.visible
                onClicked: menuFuera.popup(botonFuera, 0, botonFuera.height)
                Accessible.name: "Abrir el libro fuera de Ñawinchay"
                QQC2.ToolTip.text: "Mostrar en su carpeta o abrir en Okular o KOReader"
                QQC2.ToolTip.visible: hovered && !menuFuera.visible
                QQC2.Menu {
                    id: menuFuera
                    Repeater {
                        model: ["archivo.carpeta", "archivo.okular", "archivo.koreader"]
                        delegate: QQC2.MenuItem {
                            required property string modelData
                            readonly property var accion: ventana.accion(modelData)
                            text: accion ? accion.textoPlano : ""
                            icon.name: accion ? accion.icono : ""
                            enabled: accion ? accion.habilitada : false
                            onTriggered: if (accion) accion.disparar()
                        }
                    }
                }
            }
            BotonAccion { accion: ventana.accion("base.simular"); visible: lector.abierto; conTexto: false }
            BotonAccion { accion: ventana.accion("base.volcar"); visible: lector.abierto && lector.pendiente; conTexto: ventana.width > Kirigami.Units.gridUnit * 40 }
            BotonAccion { accion: ventana.accion("ventana.paleta"); conTexto: false }
        }
    }

    StackLayout {
        anchors.fill: parent
        currentIndex: espacio.indiceVista
        Biblioteca {
            // «Nueva mesa con este libro…», desde el menú de una fila: el diálogo vive aquí, con los demás
            onPedirMesaNueva: (fila) => dialogoMesa.abrir(fila.clave, fila.titulo)
            onPedirPorque: (fila) => dialogoPorque.abrir(fila)
        }
        // La lectura se arma con el primer libro: es media ventana (la hoja, su texto, el índice, el margen con sus
        // paneles y la cinta) y sin libro abierto no enseña nada. Quien entra a la Biblioteca y se queda mirando no
        // la paga.
        Loader {
            id: cargaLectura
            active: lector.abierto
            source: "componentes/Lectura.qml"
        }
    }

    footer: ColumnLayout {
        spacing: 0
        BarraEstado {
            Layout.fillWidth: true
            visible: !ventana.angosto
            resumen: espacio.resumen
            tareas: studio.tareas
        }
        Kirigami.NavigationTabBar {
            Layout.fillWidth: true
            visible: ventana.angosto
            actions: [
                Kirigami.Action {
                    text: "Biblioteca"; icon.name: "folder-library"; checkable: true
                    checked: espacio.vista === "biblioteca"
                    onTriggered: espacio.fijarVista("biblioteca")
                },
                Kirigami.Action {
                    text: "Leer"; icon.name: "document-preview"; checkable: true; enabled: lector.abierto
                    checked: espacio.vista === "lectura" && !(ventana.lectura && ventana.lectura.panelAbierto)
                    onTriggered: { if (ventana.lectura) ventana.lectura.cerrarPanel(); espacio.fijarVista("lectura") }
                },
                Kirigami.Action {
                    text: "Glosas"; icon.name: "view-list-text"; checkable: true; enabled: lector.abierto
                    checked: !!ventana.lectura && ventana.lectura.panelAbierto && espacio.panel === "glosas"
                    onTriggered: { espacio.fijarPanel("glosas"); espacio.fijarVista("lectura"); if (ventana.lectura) ventana.lectura.verPanel() }
                },
                Kirigami.Action {
                    text: "Pasadas"; icon.name: "chronometer"; checkable: true; enabled: lector.abierto
                    checked: !!ventana.lectura && ventana.lectura.panelAbierto && espacio.panel === "pasadas"
                    onTriggered: { espacio.fijarPanel("pasadas"); espacio.fijarVista("lectura"); if (ventana.lectura) ventana.lectura.verPanel() }
                },
                Kirigami.Action {
                    text: "Repaso"; icon.name: "view-calendar-tasks"; checkable: true; enabled: lector.abierto
                    checked: !!ventana.lectura && ventana.lectura.panelAbierto && espacio.panel === "repaso"
                    onTriggered: { espacio.fijarPanel("repaso"); espacio.fijarVista("lectura"); if (ventana.lectura) ventana.lectura.verPanel() }
                }
            ]
        }
    }

    ElegirArchivos {
        id: elegir
        titulo: "Abrir un libro"
        filtros: [{ nombre: "Libros y notas (PDF, EPUB, Markdown)", patrones: ["*.pdf", "*.epub", "*.md", "*.markdown"] }]
        onElegido: (ruta) => studio.biblioteca.abrirRuta(ruta)
    }

    DialogoNota { id: dialogoNota }
    DialogoMesa { id: dialogoMesa }
    DialogoPorque { id: dialogoPorque }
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
