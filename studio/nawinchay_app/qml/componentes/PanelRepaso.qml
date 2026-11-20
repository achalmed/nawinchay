// PanelRepaso.qml — el repaso Leitner (C3.2) de las fichas de este libro: la pregunta, «Mostrar la ficha», «La sabía»
// (sube una caja) o «Repasar luego» (vuelve a la 1). Las respuestas se simulan hasta «Guardar el repaso».
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    readonly property var e: studio.estudio
    readonly property var t: e.tarjeta
    contentWidth: availableWidth

    ColumnLayout {
        // los márgenes del margen: el contenido no toca las pestañas ni el borde de la ventana
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

        // las cinco cajas de Leitner: cada una una baldosa con cuántas fichas tiene; la de la ficha que se repasa, teñida
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            Repeater {
                model: raiz.e.cajas
                delegate: Rectangle {
                    required property var modelData
                    readonly property bool actual: raiz.t.hay === true && (raiz.t.caja || 1) === modelData.caja
                    Layout.fillWidth: true
                    implicitHeight: columna.implicitHeight + Kirigami.Units.smallSpacing * 2
                    radius: Kirigami.Units.cornerRadius
                    color: actual ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.22)
                         : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.05)
                    border.width: 1
                    border.color: actual ? Kirigami.Theme.highlightColor
                                : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.12)
                    Accessible.name: "Caja " + modelData.caja + ": " + modelData.n + (modelData.n === 1 ? " ficha" : " fichas")
                    ColumnLayout {
                        id: columna
                        anchors.centerIn: parent
                        spacing: 0
                        QQC2.Label { text: modelData.n; font.weight: Font.DemiBold; font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.3; opacity: modelData.n > 0 ? 1 : 0.45; Layout.alignment: Qt.AlignHCenter; font.features: { "tnum": 1 } }
                        QQC2.Label { text: "caja " + modelData.caja; opacity: 0.7; font.pointSize: Kirigami.Theme.smallFont.pointSize; Layout.alignment: Qt.AlignHCenter }
                    }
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
                    BotonPrincipal { text: "Mostrar la ficha"; icon.name: "view-visible"; visible: !raiz.e.mostrada; onClicked: raiz.e.mostrar() }
                    BotonPrincipal { text: "La sabía"; icon.name: "dialog-ok"; visible: raiz.e.mostrada; onClicked: raiz.e.responder(true) }
                    QQC2.Button { text: "Repasar luego"; icon.name: "view-refresh"; visible: raiz.e.mostrada; onClicked: raiz.e.responder(false) }
                }
            }
        }
        Flow {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            visible: raiz.e.respondidas > 0
            BotonPrincipal { text: "Guardar el repaso"; icon.name: "document-save"; onClicked: raiz.e.guardarRepaso() }
            QQC2.Button { text: "Descartar"; icon.name: "edit-undo"; flat: true; onClicked: raiz.e.descartarRepaso() }
        }
    }
}
