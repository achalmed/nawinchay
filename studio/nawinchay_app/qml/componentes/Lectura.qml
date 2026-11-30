// Lectura.qml — el libro abierto: el índice a la izquierda, la hoja (PDF) o el capítulo (EPUB) al centro, las glosas al
// margen y la cinta de la lectura abajo. Los bordes de los paneles se arrastran (su ancho se recuerda) y cada panel se
// muestra o se esconde (Ver › Índice, F9; Ver › Margen, F8). A poco ancho (celular), la hoja ocupa todo: el índice se esconde y las glosas
// suben desde abajo en un cajón.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Item {
    id: raiz
    readonly property var lector: studio.lector
    readonly property bool angosto: width < Kirigami.Units.gridUnit * 46
    readonly property bool sinIndice: width < Kirigami.Units.gridUnit * 64
    readonly property bool panelAbierto: cajon.opened
    // a ancho de celular, el margen sube en un cajón (desde «Para hoy» o la barra de abajo); en escritorio ya está a la vista
    function verPanel() { if (raiz.angosto) cajon.open() }
    function cerrarPanel() { cajon.close() }
    function buscar() { barraLectura.abrirBusqueda() }

    // el reloj de la lectura (2026-11-22): se detiene con la ventana en segundo plano, y mover el ratón sobre el libro es
    // una señal de lectura (a lo sumo una cada 5 s); cada tramo sin señales cuenta como mucho 2 min (anotaciones.TOPE_TRAMO)
    readonly property bool ventanaActiva: Window.active
    onVentanaActivaChanged: raiz.lector.fijarVentanaActiva(raiz.ventanaActiva)
    HoverHandler {
        onPointChanged: if (raiz.lector.abierto && !esperaRaton.running) { raiz.lector.actividad(); esperaRaton.start() }
    }
    Timer { id: esperaRaton; interval: 5000 }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        // los bordes entre el índice, la hoja y el margen se arrastran; el ancho se recuerda (lector.fijarAnchos)
        QQC2.SplitView {
            id: division
            Layout.fillWidth: true
            Layout.fillHeight: true
            orientation: Qt.Horizontal
            onResizingChanged: if (!resizing) raiz.lector.fijarAnchos(indice.visible ? indice.width : 0, margen.visible ? margen.width : 0)

            PanelIndice {
                id: indice
                QQC2.SplitView.preferredWidth: raiz.lector.anchoIndice > 0 ? raiz.lector.anchoIndice : Kirigami.Units.gridUnit * 13
                QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 8
                QQC2.SplitView.maximumWidth: Kirigami.Units.gridUnit * 30
                visible: !raiz.sinIndice && lector.abierto && lector.verIndice
            }

            Item {
                QQC2.SplitView.fillWidth: true
                QQC2.SplitView.minimumWidth: Math.min(Kirigami.Units.gridUnit * 16, division.width)
                // sin este tope, con el índice y el margen escondidos (el celular) la hoja quedaba más ancha que la
                // ventana y «Al ancho» se salía por la derecha
                QQC2.SplitView.maximumWidth: division.width - (indice.visible ? indice.width : 0) - (margen.visible ? margen.width : 0)
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 0
                    BarraLectura { id: barraLectura; objectName: "barraLectura"; Layout.fillWidth: true; visible: lector.abierto }
                    Kirigami.Separator { Layout.fillWidth: true; visible: lector.abierto }
                    // La hoja, su texto corrido, o las dos lado a lado (decisiones §2.15). Un PDF leído como texto usa
                    // el mismo lector que el EPUB, y por eso «Aa», la voz y el enfoque de línea valen igual ahí; el PDF
                    // no se convierte, solo se lee de otro modo. En paralelo no hay nada que sincronizar: las dos
                    // vistas enseñan `lector.unidad`, que en un PDF es la hoja, así que desplazarse por las hojas
                    // recarga el texto y pasar de hoja en el texto mueve la pila de hojas.
                    QQC2.SplitView {
                        id: lecturas
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumWidth: 0
                        orientation: Qt.Horizontal
                        onResizingChanged: if (!resizing && raiz.lector.enParalelo) raiz.lector.fijarAnchoHoja(hoja.width)
                        Loader {
                            id: hoja
                            active: lector.abierto && lector.enHoja
                            visible: active
                            QQC2.SplitView.preferredWidth: raiz.lector.anchoHoja > 0 ? raiz.lector.anchoHoja : lecturas.width / 2
                            QQC2.SplitView.minimumWidth: Math.min(Kirigami.Units.gridUnit * 12, lecturas.width / 3)
                            QQC2.SplitView.fillWidth: !texto.visible      // sola, ocupa todo
                            sourceComponent: pdf
                        }
                        Loader {
                            id: texto
                            active: lector.abierto && (lector.formato !== "pdf" || lector.enTexto)
                            visible: active
                            QQC2.SplitView.fillWidth: true
                            QQC2.SplitView.minimumWidth: Math.min(Kirigami.Units.gridUnit * 12, lecturas.width / 3)
                            sourceComponent: flujo
                        }
                    }
                }
                BarraAnotar {
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: Kirigami.Units.largeSpacing
                    disponible: parent.width - Kirigami.Units.largeSpacing * 2
                    width: Math.min(implicitWidth, disponible)
                    visible: lector.haySeleccion
                }
                QQC2.RoundButton {
                    visible: (raiz.angosto || !lector.verMargen) && lector.abierto && !lector.haySeleccion
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.margins: Kirigami.Units.largeSpacing
                    icon.name: "view-list-text"
                    text: lector.totalGlosas
                    onClicked: raiz.angosto ? cajon.open() : lector.fijarVerMargen(true)
                    Accessible.name: "Ver las glosas"
                }
            }

            PanelLateral {
                id: margen
                QQC2.SplitView.preferredWidth: raiz.lector.anchoMargen > 0 ? raiz.lector.anchoMargen : Kirigami.Units.gridUnit * 21
                QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 14
                QQC2.SplitView.maximumWidth: Kirigami.Units.gridUnit * 40
                visible: !raiz.angosto && lector.verMargen
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        CintaLectura { Layout.fillWidth: true; visible: lector.abierto }
    }

    Component { id: pdf; LectorPdf {} }
    Component { id: flujo; LectorFlujo {} }

    // El cajón es el margen a ancho de celular: en escritorio no se abre nunca, así que su panel se arma cuando hace
    // falta (otro juego de paneles de los de arriba, que es como se armaba siempre al abrir la ventana)
    Kirigami.OverlayDrawer {
        id: cajon
        edge: Qt.BottomEdge
        height: raiz.height * 0.6
        contentItem: Loader {
            active: raiz.angosto || cajon.opened
            source: "PanelLateral.qml"
        }
    }
}
