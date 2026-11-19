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

    FontMetrics { id: medida; font: pestanas.font }
    QQC2.TabBar {
        id: pestanas
        readonly property real textoTotal: {
            let t = 0
            for (let i = 0; i < espacio.paneles.length; ++i) t += medida.advanceWidth(espacio.paneles[i].texto) + Kirigami.Units.largeSpacing * 2
            return Math.max(1, t)
        }
        Layout.fillWidth: true
        Layout.preferredWidth: raiz.width
        currentIndex: espacio.indicePanel
        onCurrentIndexChanged: espacio.fijarPanelPorIndice(currentIndex)
        Repeater {
            model: espacio.paneles.length
            delegate: QQC2.TabButton {
                required property int index
                // cada pestaña en proporción a su texto: todas a la vista y sin recortar mientras el margen alcance
                width: raiz.width * (medida.advanceWidth(text) + Kirigami.Units.largeSpacing * 2) / pestanas.textoTotal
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
