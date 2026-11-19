// Lectura.qml — el libro abierto: el índice a la izquierda, la hoja (PDF) o el capítulo (EPUB) al centro, las glosas al
// margen y la cinta de la lectura abajo. A poco ancho (celular), la hoja ocupa todo: el índice se esconde y las glosas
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

    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            PanelIndice {
                Layout.fillWidth: false
                Layout.preferredWidth: Kirigami.Units.gridUnit * 13
                Layout.maximumWidth: Kirigami.Units.gridUnit * 13
                Layout.fillHeight: true
                visible: !raiz.sinIndice && lector.abierto
            }
            Kirigami.Separator { Layout.fillHeight: true; visible: !raiz.sinIndice && lector.abierto }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 0
                    BarraLectura { id: barraLectura; objectName: "barraLectura"; Layout.fillWidth: true; visible: lector.abierto }
                    Kirigami.Separator { Layout.fillWidth: true; visible: lector.abierto }
                    Loader {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        active: lector.abierto
                        sourceComponent: lector.formato === "pdf" ? pdf : flujo
                    }
                }
                BarraAnotar {
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: Kirigami.Units.largeSpacing
                    width: Math.min(Kirigami.Units.gridUnit * 42, parent.width - Kirigami.Units.largeSpacing * 2)
                    visible: lector.haySeleccion
                }
                QQC2.RoundButton {
                    visible: raiz.angosto && lector.abierto && !lector.haySeleccion
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.margins: Kirigami.Units.largeSpacing
                    icon.name: "view-list-text"
                    text: lector.totalGlosas
                    onClicked: cajon.open()
                    Accessible.name: "Ver las glosas"
                }
            }

            Kirigami.Separator { Layout.fillHeight: true; visible: !raiz.angosto }
            PanelLateral {
                Layout.fillWidth: false
                Layout.preferredWidth: Kirigami.Units.gridUnit * 21
                Layout.maximumWidth: Kirigami.Units.gridUnit * 21
                Layout.fillHeight: true
                visible: !raiz.angosto
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        CintaLectura { Layout.fillWidth: true; visible: lector.abierto }
    }

    Component { id: pdf; LectorPdf {} }
    Component { id: flujo; LectorFlujo {} }

    Kirigami.OverlayDrawer {
        id: cajon
        edge: Qt.BottomEdge
        height: raiz.height * 0.6
        contentItem: PanelLateral {}
    }
}
