// PanelLateral.qml — el margen con sus pestañas: Glosas (lo anotado por todos los lectores), Pasadas (C3.4), Obra (la
// ficha de obra, C3.1), Repaso (Leitner, C3.2), Lectura (las horas de todos los lectores) y Guía (la lectura guiada por prompt).
// Ctrl+Alt+1 a Ctrl+Alt+6.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var espacio: studio.espacio
    spacing: 0

    QQC2.TabBar {
        id: pestanas
        Layout.fillWidth: true
        Layout.preferredWidth: raiz.width
        currentIndex: espacio.indicePanel
        onCurrentIndexChanged: espacio.fijarPanelPorIndice(currentIndex)
        Repeater {
            model: espacio.paneles.length
            delegate: QQC2.TabButton {
                required property int index
                width: raiz.width / Math.max(1, espacio.paneles.length)          // todas caben en el margen
                text: espacio.paneles[index].texto
                QQC2.ToolTip.text: "Ctrl+Alt+" + (index + 1)
                QQC2.ToolTip.visible: hovered
            }
        }
    }
    StackLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        currentIndex: espacio.indicePanel
        PanelGlosas {}
        PanelPasadas {}
        PanelObra {}
        PanelRepaso {}
        PanelEstadisticas {}
        PanelGuia {}
    }
}
