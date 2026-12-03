// Biblioteca.qml — la portada de la maqueta aprobada (2026-11-19): arriba, buscar en la biblioteca, en lo subrayado o en
// las fichas, el orden y «Abrir archivo…»; a la izquierda, los estantes con su cifra (Leyendo ahora, Por fichar, Para
// repasar hoy, Leídos, Toda la biblioteca, las colecciones de Calibre y las carpetas de Markdown); al centro, los libros
// del estante; a la derecha, «Para hoy». A ancho de celular, una columna: los estantes en un desplegable y «Para hoy»
// debajo de la lista. Todo lo lee Python (studio.biblioteca); aquí no se toca el disco. El menú de una fila (clic derecho)
// la retira de «Leyendo ahora», olvida un archivo suelto, lo muestra en Dolphin o lo abre en Okular.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

Item {
    id: raiz
    objectName: "biblioteca"
    readonly property var bib: studio.biblioteca
    readonly property bool angosto: width < Kirigami.Units.gridUnit * 46
    readonly property bool sinHoy: width < Kirigami.Units.gridUnit * 64

    // ---------------------------------------------------------------- el menú de una fila (se crea al primer uso: no
    // retrasa la carga de la ventana)
    property var menuFila: null
    signal pedirMesaNueva(var fila)         // lo atiende Main.qml, donde viven los diálogos
    signal pedirPorque(var fila)

    function abrirMenuFila(fila) {
        if (!raiz.menuFila)
            raiz.menuFila = componenteMenuFila.createObject(raiz)
        raiz.menuFila.abrirPara(fila)
    }
    Component {
        id: componenteMenuFila
        QQC2.Menu {
            id: menuFila
            property var f: ({})
            function abrirPara(fila) { menuFila.f = fila; menuFila.popup() }
            QQC2.MenuItem {
                text: "Abrir"
                icon.name: "document-open"
                enabled: menuFila.f.existe !== false || !!menuFila.f.enBiblioteca
                onTriggered: raiz.bib.abrirFila(menuFila.f.clave)
            }
            QQC2.MenuItem {
                text: "Retirar de «Leyendo ahora»"
                icon.name: "list-remove"
                visible: !!menuFila.f.enLeyendo
                height: visible ? implicitHeight : 0
                onTriggered: raiz.bib.retirarDeLeyendo(menuFila.f.clave)
            }
            QQC2.MenuItem {
                text: "Olvidar este archivo"
                icon.name: "edit-clear-history"
                visible: !menuFila.f.enBiblioteca && !!menuFila.f.ruta
                height: visible ? implicitHeight : 0
                onTriggered: raiz.bib.olvidarFila(menuFila.f.clave)
            }
            QQC2.MenuSeparator {}
            QQC2.Menu {
                title: "Añadir a una mesa"
                icon.name: "folder-add"
                enabled: !!menuFila.f.enBiblioteca          // una mesa guarda obras de la biblioteca, no archivos sueltos
                Repeater {
                    model: raiz.bib.mesasGuardadas
                    QQC2.MenuItem {
                        required property var modelData
                        text: modelData.texto + " (" + modelData.obras + ")"
                        onTriggered: raiz.bib.anadirAMesa(menuFila.f.clave, modelData.nombre)
                    }
                }
                QQC2.MenuSeparator { visible: raiz.bib.mesasGuardadas.length > 0 }
                QQC2.MenuItem {
                    text: "Nueva mesa con este libro…"
                    icon.name: "folder-new"
                    onTriggered: raiz.pedirMesaNueva(menuFila.f)
                }
            }
            QQC2.MenuItem {
                text: "Escribir el porqué…"
                icon.name: "document-edit"
                visible: raiz.bib.mesaAbierta !== "" && !!menuFila.f.enBiblioteca
                height: visible ? implicitHeight : 0
                onTriggered: raiz.pedirPorque(menuFila.f)
            }
            QQC2.MenuItem {
                text: "Quitar de esta mesa"
                icon.name: "list-remove"
                visible: raiz.bib.mesaAbierta !== "" && !!menuFila.f.enBiblioteca
                height: visible ? implicitHeight : 0
                onTriggered: raiz.bib.quitarDeMesa(menuFila.f.clave)
            }
            QQC2.MenuSeparator {}
            QQC2.MenuItem {
                text: "Mostrar en Dolphin"
                icon.name: "system-file-manager"
                enabled: menuFila.f.existe !== false || !!menuFila.f.enBiblioteca
                onTriggered: raiz.bib.mostrarEnCarpeta(menuFila.f.clave)
            }
            QQC2.MenuItem {
                text: "Abrir en Okular"
                icon.name: "okular"
                visible: menuFila.f.formato === "pdf" || menuFila.f.formato === "epub"
                height: visible ? implicitHeight : 0
                enabled: menuFila.f.existe !== false || !!menuFila.f.enBiblioteca
                onTriggered: raiz.bib.abrirEnOkular(menuFila.f.clave)
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ---------------------------------------------------------------- la barra
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing
            Kirigami.SearchField {
                id: buscador
                Layout.fillWidth: true
                Layout.maximumWidth: Kirigami.Units.gridUnit * 30
                placeholderText: "Buscar en la biblioteca, en lo subrayado o en las fichas"
                delaySearch: true
                onAccepted: raiz.bib.buscar(text)
                Accessible.name: "Buscar en la biblioteca, en lo subrayado o en las fichas"
            }
            QQC2.ComboBox {
                visible: raiz.angosto
                Layout.fillWidth: true
                model: raiz.bib.estantes
                textRole: "texto"
                valueRole: "clave"
                currentIndex: { for (let i = 0; i < raiz.bib.estantes.length; ++i) if (raiz.bib.estantes[i].clave === raiz.bib.estante) return i; return 0 }
                onActivated: { buscador.text = ""; raiz.bib.fijarEstante(currentValue) }
                Accessible.name: "Estante"
            }
            Item { Layout.fillWidth: true; visible: !raiz.angosto }
            QQC2.Label { text: "Ordenar:"; visible: !raiz.angosto; opacity: 0.7 }
            QQC2.ComboBox {
                visible: !raiz.angosto
                model: raiz.bib.ordenes
                textRole: "texto"
                valueRole: "clave"
                currentIndex: { for (let i = 0; i < raiz.bib.ordenes.length; ++i) if (raiz.bib.ordenes[i].clave === raiz.bib.orden) return i; return 0 }
                onActivated: raiz.bib.fijarOrden(currentValue)
                Accessible.name: "Ordenar por"
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }

        // los bordes entre las tres columnas se arrastran y su ancho se recuerda (bib.fijarAnchos), como los paneles
        // de la lectura; la SplitView pone el tirador, así que entre columnas ya no va un separador a mano
        QQC2.SplitView {
            id: columnas
            Layout.fillWidth: true
            Layout.fillHeight: true
            orientation: Qt.Horizontal
            onResizingChanged: if (!resizing) raiz.bib.fijarAnchos(columnaEstantes.visible ? columnaEstantes.width : 0,
                                                                   columnaHoy.visible ? columnaHoy.width : 0)

            // ------------------------------------------------------------ los estantes
            QQC2.ScrollView {
                id: columnaEstantes
                visible: !raiz.angosto
                QQC2.SplitView.preferredWidth: raiz.bib.anchoEstantes > 0 ? raiz.bib.anchoEstantes : Kirigami.Units.gridUnit * 13
                QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 8
                QQC2.SplitView.maximumWidth: Kirigami.Units.gridUnit * 30
                QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
                ListView {
                    id: estantes
                    model: raiz.bib.estantes
                    clip: true
                    topMargin: Kirigami.Units.smallSpacing
                    leftMargin: Kirigami.Units.smallSpacing
                    rightMargin: Kirigami.Units.smallSpacing
                    section.property: "grupo"
                    section.delegate: Kirigami.ListSectionHeader {
                        required property string section
                        width: ListView.view.width - Kirigami.Units.smallSpacing * 2
                        text: section
                        visible: section !== ""
                        height: visible ? implicitHeight : 0
                    }
                    delegate: QQC2.ItemDelegate {
                        id: estante
                        required property var modelData
                        readonly property bool elegido: raiz.bib.busqueda === "" && raiz.bib.estante === modelData.clave
                        width: ListView.view.width - Kirigami.Units.smallSpacing * 2
                        // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
                        // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
                        leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                        topPadding: Kirigami.Units.smallSpacing * 2; bottomPadding: Kirigami.Units.smallSpacing * 2
                        background: FondoSeleccion { elegida: estante.elegido; sobre: estante.hovered; pulsada: estante.pressed; foco: estante.visualFocus }
                        onClicked: { buscador.text = ""; raiz.bib.fijarEstante(modelData.clave) }
                        Accessible.name: modelData.texto + ", " + modelData.n
                        // con la columna estrecha el título se corta: la ayuda emergente lo dice entero, y con él su detalle
                        QQC2.ToolTip.text: modelData.texto + (modelData.detalle ? " · " + modelData.detalle : "")
                        QQC2.ToolTip.visible: estante.hovered && (rotulo.truncated || !!modelData.detalle)
                        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                        contentItem: RowLayout {
                            QQC2.Label { id: rotulo; text: modelData.texto; elide: Text.ElideRight; Layout.fillWidth: true; font.weight: estante.elegido ? Font.DemiBold : Font.Normal }
                            QQC2.Label { text: modelData.n.toLocaleString(Qt.locale(), "f", 0); opacity: estante.elegido ? 0.9 : 0.6; font.features: { "tnum": 1 } }
                        }
                    }
                }
            }
            // ------------------------------------------------------------ la lista (y, angosto, «Para hoy» debajo)
            QQC2.ScrollView {
                id: desplazable
                QQC2.SplitView.fillWidth: true
                QQC2.SplitView.minimumWidth: Math.min(Kirigami.Units.gridUnit * 16, columnas.width)
                contentWidth: availableWidth

                ColumnLayout {
                    width: desplazable.availableWidth
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        level: 2
                        text: raiz.bib.tituloLista
                        Layout.margins: Kirigami.Units.largeSpacing
                        Layout.leftMargin: Kirigami.Units.largeSpacing * 2
                        Layout.bottomMargin: Kirigami.Units.smallSpacing
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                    QQC2.BusyIndicator {
                        visible: raiz.bib.cargando && !raiz.bib.leida
                        running: visible
                        Layout.alignment: Qt.AlignHCenter
                    }
                    Kirigami.PlaceholderMessage {
                        Layout.fillWidth: true
                        Layout.margins: Kirigami.Units.gridUnit * 2
                        visible: raiz.bib.leida && raiz.bib.filas.length === 0 && raiz.bib.subrayados.length === 0 && raiz.bib.fichas.length === 0
                        icon.name: raiz.bib.busqueda !== "" ? "edit-find" : "folder-library"
                        text: raiz.bib.busqueda !== "" ? "Nada dice eso" : (raiz.bib.vacia ? "Abra un PDF, un EPUB o un Markdown" : "Este estante está vacío")
                        explanation: raiz.bib.busqueda !== "" ? "Se buscó en los títulos, autores y claves, en lo subrayado en cualquier lector y en las fichas de los escritos."
                                     : (raiz.bib.vacia ? "Lo que se anota aquí va a la base de lectura, junto con lo de KOReader, Zotero, Okular y Yachay." : "")
                        helpfulAction: Kirigami.Action {
                            enabled: raiz.bib.vacia
                            text: "Abrir…"
                            icon.name: "document-open"
                            onTriggered: studio.acciones.accion("archivo.abrir").disparar()
                        }
                    }

                    Repeater {
                        model: raiz.bib.filas
                        delegate: FilaLibro {
                            required property var modelData
                            Layout.fillWidth: true
                            fila: modelData
                            angosto: raiz.angosto
                            onAbrir: raiz.bib.abrirFila(modelData.clave)
                            onSeguir: raiz.bib.seguirAhi(modelData.clave)
                            onMenu: raiz.abrirMenuFila(modelData)
                        }
                    }

                    // lo subrayado y las fichas que dicen lo buscado
                    Kirigami.ListSectionHeader {
                        Layout.fillWidth: true
                        visible: raiz.bib.subrayados.length > 0
                        text: "En lo subrayado (" + raiz.bib.subrayados.length + ")"
                    }
                    Repeater {
                        model: raiz.bib.subrayados
                        delegate: QQC2.ItemDelegate {
                            required property var modelData
                            Layout.fillWidth: true
                            onClicked: raiz.bib.abrirSubrayado(modelData.calibre_id, modelData.uid)
                            Accessible.name: "Abrir el subrayado de " + modelData.libro
                            contentItem: ColumnLayout {
                                spacing: 0
                                QQC2.Label { text: "«" + modelData.texto + "»"; font.italic: true; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; Layout.fillWidth: true }
                                QQC2.Label { text: [modelData.libro, modelData.lugar, modelData.vive].filter(x => x).join(" · "); opacity: 0.65; elide: Text.ElideRight; Layout.fillWidth: true }
                            }
                        }
                    }
                    Kirigami.ListSectionHeader {
                        Layout.fillWidth: true
                        visible: raiz.bib.fichas.length > 0
                        text: "En las fichas (" + raiz.bib.fichas.length + ")"
                    }
                    Repeater {
                        model: raiz.bib.fichas
                        delegate: QQC2.ItemDelegate {
                            required property var modelData
                            Layout.fillWidth: true
                            onClicked: raiz.bib.abrirDeCalibre(modelData.calibre_id)
                            Accessible.name: "Abrir el libro de la ficha " + modelData.nombre
                            contentItem: ColumnLayout {
                                spacing: 0
                                QQC2.Label { text: modelData.texto; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; Layout.fillWidth: true }
                                QQC2.Label { text: [modelData.tipo === "parafrasis" ? "Paráfrasis" : "Textual", modelData.libro, modelData.lugar, modelData.escrito].filter(x => x).join(" · "); opacity: 0.65; elide: Text.ElideRight; Layout.fillWidth: true }
                            }
                        }
                    }

                    ParaHoy {
                        visible: raiz.sinHoy && raiz.bib.paraHoy.length > 0
                        Layout.fillWidth: true
                        Layout.topMargin: Kirigami.Units.largeSpacing
                    }
                    Item { Layout.preferredHeight: Kirigami.Units.gridUnit }
                }
            }

            // ------------------------------------------------------------ «Para hoy»
            QQC2.ScrollView {
                id: columnaHoy
                visible: !raiz.sinHoy
                QQC2.SplitView.preferredWidth: raiz.bib.anchoHoy > 0 ? raiz.bib.anchoHoy : Kirigami.Units.gridUnit * 17
                QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 12
                QQC2.SplitView.maximumWidth: Kirigami.Units.gridUnit * 30
                contentWidth: availableWidth
                ParaHoy { width: columnaHoy.availableWidth }
            }
        }
    }
}
