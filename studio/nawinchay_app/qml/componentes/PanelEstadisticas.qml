// PanelEstadisticas.qml — «Lectura»: las horas de este libro en todos los lectores (cada uno con su avance), sesiones,
// días y páginas por hora; abajo, las últimas 12 semanas de toda la base (todas las obras, todos los lectores).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.ScrollView {
    id: raiz
    readonly property var s: studio.estadisticas
    readonly property var l: s.libro
    readonly property var g: s.total
    contentWidth: availableWidth

    ColumnLayout {
        width: raiz.availableWidth - Kirigami.Units.largeSpacing
        x: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Heading { level: 4; text: "Este libro" }
        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            visible: raiz.l.tiempo !== undefined
            text: (raiz.l.tiempo || "0 min") + " en " + (raiz.l.sesiones || 0) + " sesiones"
                  + (raiz.l.dias ? " · " + raiz.l.dias + " días" : "")
                  + (raiz.l.paginasHora ? " · " + raiz.l.paginasHora + " páginas por hora" : "")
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
        Item {
            id: barras
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 6
            Accessible.name: "Horas de lectura por semana"
            Row {
                anchors.fill: parent
                spacing: 2
                Repeater {
                    model: raiz.s.semanas
                    delegate: Item {
                        required property var modelData
                        width: (barras.width - 2 * 11) / 12
                        height: barras.height
                        Rectangle {
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: etiqueta.height
                            width: parent.width
                            height: Math.max(1, (parent.height - etiqueta.height) * modelData.proporcion)
                            color: Kirigami.Theme.highlightColor
                            opacity: modelData.segundos > 0 ? 0.85 : 0.2
                        }
                        QQC2.Label {
                            id: etiqueta
                            anchors.bottom: parent.bottom
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: modelData.horas > 0 ? modelData.horas : ""
                            font: Kirigami.Theme.smallFont
                            opacity: 0.7
                        }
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
