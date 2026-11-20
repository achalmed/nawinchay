// PanelLateral.qml — el margen con sus pestañas: Glosas (lo anotado por todos los lectores), Pasadas (C3.4), Obra (la
// ficha de obra, C3.1), Repaso (Leitner, C3.2), Horas (las horas de todos los lectores) y Guía (la lectura guiada por
// prompt). Ctrl+Alt+1 a Ctrl+Alt+6. Las pestañas son un selector segmentado (el acabado de la familia) en una cabecera del
// mismo alto que la barra de la hoja y la del índice; si el margen es tan angosto que no caben, un desplegable.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz
    readonly property var espacio: studio.espacio
    readonly property var opciones: espacio.paneles.map((p, i) => ({ clave: p.nombre, texto: p.texto, atajo: "Ctrl+Alt+" + (i + 1) }))
    spacing: 0

    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.5
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        SelectorSegmentado {
            id: pestanas
            titulo: "Paneles del margen"
            compacto: true
            visible: implicitWidth <= raiz.width - Kirigami.Units.smallSpacing * 2
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            Layout.fillWidth: false
            opciones: raiz.opciones
            actual: raiz.espacio.panel
            onElegida: (clave) => raiz.espacio.fijarPanel(clave)
        }
        QQC2.ComboBox {
            visible: !pestanas.visible
            Layout.fillWidth: true
            model: raiz.opciones
            textRole: "texto"
            valueRole: "clave"
            currentIndex: raiz.espacio.indicePanel
            onActivated: raiz.espacio.fijarPanel(currentValue)
            Accessible.name: "Panel del margen"
        }
    }
    Kirigami.Separator { Layout.fillWidth: true }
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
        PanelPlan {}
    }
}
