// FilaLibro.qml — un libro en la portada: título, autores y dónde se leyó, y su avance. Clic: abrirlo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.ItemDelegate {
    id: fila
    property string titulo: ""
    property string detalle: ""
    property real fraccion: 0
    property bool activo: true
    property string icono: "application-pdf"
    signal abrir()
    signal olvidar()

    Layout.leftMargin: Kirigami.Units.largeSpacing
    Layout.rightMargin: Kirigami.Units.largeSpacing
    enabled: activo
    onClicked: fila.abrir()
    Accessible.name: "Abrir " + titulo

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing
        Kirigami.Icon {
            source: fila.icono
            implicitWidth: Kirigami.Units.iconSizes.medium
            implicitHeight: implicitWidth
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing / 2
            QQC2.Label { text: fila.titulo; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
            QQC2.Label { text: fila.detalle; opacity: 0.75; elide: Text.ElideRight; Layout.fillWidth: true }
            QQC2.ProgressBar { from: 0; to: 1; value: fila.fraccion; Layout.fillWidth: true; Layout.maximumWidth: Kirigami.Units.gridUnit * 24 }
        }
        QQC2.Label { text: Math.round(fila.fraccion * 100) + " %"; opacity: 0.75 }
        QQC2.ToolButton {
            icon.name: "edit-clear-history"
            visible: fila.activo === false || fila.hovered
            onClicked: fila.olvidar()
            Accessible.name: "Quitar de los recientes"
            QQC2.ToolTip.text: "Quitar de los recientes"
            QQC2.ToolTip.visible: hovered
        }
    }
}
