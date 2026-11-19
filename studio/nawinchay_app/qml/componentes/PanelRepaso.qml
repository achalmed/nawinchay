// PanelRepaso.qml — el repaso Leitner (C3.2) de las fichas de este libro: la pregunta, «Mostrar la ficha», «La sabía»
// (sube una caja) o «Repasar luego» (vuelve a la 1). Las respuestas se simulan hasta «Guardar el repaso».
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.ScrollView {
    id: raiz
    readonly property var e: studio.estudio
    readonly property var t: e.tarjeta
    contentWidth: availableWidth

    ColumnLayout {
        width: raiz.availableWidth - Kirigami.Units.largeSpacing
        x: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            Layout.fillWidth: true
            Repeater {
                model: raiz.e.cajas
                delegate: ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 0
                    QQC2.Label { text: modelData.n; font.bold: true; Layout.alignment: Qt.AlignHCenter; font.features: { "tnum": 1 } }
                    QQC2.Label { text: "caja " + modelData.caja; opacity: 0.7; font: Kirigami.Theme.smallFont; Layout.alignment: Qt.AlignHCenter }
                }
            }
        }
        QQC2.BusyIndicator { visible: raiz.e.cargandoRepaso; running: visible; Layout.alignment: Qt.AlignHCenter }
        QQC2.Label {
            text: raiz.e.cargandoRepaso ? "Buscando las fichas de este libro en sus escritos…" : raiz.e.resumenRepaso
            wrapMode: Text.Wrap
            opacity: 0.8
            Layout.fillWidth: true
        }

        Kirigami.AbstractCard {
            visible: raiz.t.hay === true
            Layout.fillWidth: true
            contentItem: ColumnLayout {
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label {
                    text: (raiz.t.escrito || "") + (raiz.t.pagina ? " · p. " + raiz.t.pagina : "") + " · caja " + (raiz.t.caja || 1)
                    opacity: 0.7
                    font: Kirigami.Theme.smallFont
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }
                QQC2.Label { text: raiz.t.pregunta || ""; wrapMode: Text.Wrap; font.bold: true; Layout.fillWidth: true }
                Kirigami.Separator { Layout.fillWidth: true; visible: raiz.e.mostrada }
                QQC2.Label {
                    visible: raiz.e.mostrada
                    text: "«" + (raiz.t.cita || "") + "»"
                    font.italic: true
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    QQC2.Button { text: "Mostrar la ficha"; visible: !raiz.e.mostrada; onClicked: raiz.e.mostrar() }
                    QQC2.Button { text: "La sabía"; icon.name: "go-up"; visible: raiz.e.mostrada; onClicked: raiz.e.responder(true) }
                    QQC2.Button { text: "Repasar luego"; icon.name: "go-first"; visible: raiz.e.mostrada; onClicked: raiz.e.responder(false) }
                }
            }
        }
        Flow {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            visible: raiz.e.respondidas > 0
            QQC2.Button { text: "Guardar el repaso"; icon.name: "document-save"; highlighted: true; onClicked: raiz.e.guardarRepaso() }
            QQC2.Button { text: "Descartar"; icon.name: "edit-undo"; onClicked: raiz.e.descartarRepaso() }
        }
    }
}
