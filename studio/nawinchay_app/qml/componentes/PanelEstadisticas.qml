// PanelEstadisticas.qml — «Lectura»: las horas de este libro en todos los lectores (cada uno con su avance), sesiones,
// días y páginas por hora; abajo, las últimas 12 semanas de toda la base (todas las obras, todos los lectores).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.ScrollView {
    id: raiz
    implicitWidth: 0            // el panel no pide ancho: se lo da el margen (ver `Perezoso` en PanelLateral.qml)
    readonly property var s: studio.estadisticas
    readonly property var l: s.libro
    readonly property var g: s.total
    contentWidth: availableWidth

    ColumnLayout {
        // los márgenes del margen: el contenido no toca las pestañas ni el borde de la ventana
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

        Kirigami.Heading { level: 4; text: "Este libro" }
        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            visible: raiz.l.tiempo !== undefined
            text: (raiz.l.tiempo || "0 min") + " en " + (raiz.l.sesiones || 0) + " sesiones"
                  + (raiz.l.dias ? " · " + raiz.l.dias + " días" : "")
                  + (raiz.l.paginasHora ? " · " + Number(raiz.l.paginasHora).toLocaleString(Qt.locale(), "f", 1) + " páginas por hora" : "")
        }
        Repeater {
            model: raiz.l.origenes || []
            delegate: RowLayout {
                required property var modelData
                Layout.fillWidth: true
                QQC2.Label { text: modelData.nombre; Layout.preferredWidth: Kirigami.Units.gridUnit * 5 }
                QQC2.ProgressBar { from: 0; to: 100; value: Math.max(0, modelData.porcentaje); Layout.fillWidth: true }
                QQC2.Label { text: (modelData.porcentaje >= 0 ? modelData.porcentaje + " % · " : "") + modelData.tiempo; opacity: 0.8 }
            }
        }
        QQC2.Label {
            visible: !!raiz.l.primera
            text: "Desde el " + (raiz.l.primera || "") + "; la última vez, el " + (raiz.l.ultima || "")
            opacity: 0.7
            font: Kirigami.Theme.smallFont
        }

        Kirigami.Separator { Layout.fillWidth: true }
        Kirigami.Heading { level: 4; text: "Las últimas 12 semanas, en todos los lectores" }
        // las horas por semana: barras redondeadas del acento (tenue la semana sin lectura), las horas encima y la semana
        // debajo (una de cada dos, para que no se monten). El Grafico de la base (QuickCharts) no pinta con el render de
        // software de las capturas y monta las doce etiquetas en un margen angosto: queda pedido a gui-comun.
        Item {
            id: barras
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 7
            Accessible.name: "Horas de lectura por semana"
            readonly property real paso: width / Math.max(1, (raiz.s.semanas || []).length)
            readonly property real alto: height - etiquetaAlto.implicitHeight * 2 - Kirigami.Units.smallSpacing * 2
            QQC2.Label { id: etiquetaAlto; visible: false; text: "0"; font.pointSize: Kirigami.Theme.smallFont.pointSize }
            Rectangle {          // la línea de base
                x: 0; width: parent.width; height: 1
                y: etiquetaAlto.implicitHeight + Kirigami.Units.smallSpacing + barras.alto
                color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.2)
            }
            Repeater {
                model: raiz.s.semanas
                delegate: Item {
                    required property var modelData
                    required property int index
                    x: index * barras.paso
                    width: barras.paso
                    height: barras.height
                    Rectangle {
                        id: barra
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: Math.max(Kirigami.Units.smallSpacing, parent.width * 0.62)
                        height: Math.max(2, barras.alto * modelData.proporcion)
                        y: etiquetaAlto.implicitHeight + Kirigami.Units.smallSpacing + barras.alto - height
                        radius: Math.min(width / 2, Kirigami.Units.cornerRadius)
                        color: modelData.segundos > 0 ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.75)
                                                      : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.12)
                    }
                    QQC2.Label {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: barra.y - height - 1
                        visible: modelData.horas > 0
                        text: Number(modelData.horas).toLocaleString(Qt.locale(), "f", 1)
                        font.pointSize: Kirigami.Theme.smallFont.pointSize * 0.9
                        opacity: 0.75
                    }
                    QQC2.Label {
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        visible: (index % 2) === ((raiz.s.semanas || []).length - 1) % 2
                        text: modelData.etiqueta || ""
                        font.pointSize: Kirigami.Theme.smallFont.pointSize * 0.9
                        opacity: 0.6
                    }
                }
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            visible: raiz.g.tiempo !== undefined
            text: "En total, " + (raiz.g.tiempo || "") + " en " + (raiz.g.libros || 0) + " libros · este mes, " + (raiz.g.mes || "0 min")
                  + " · " + (raiz.g.dias30 || 0) + " días leídos en los últimos 30 · racha de " + (raiz.g.racha || 0) + " días"
            opacity: 0.8
        }
    }
}
