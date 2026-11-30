// PanelRepaso.qml — el repaso Leitner (C3.2) de las fichas de este libro, como tarjetas de estudio (2026-11-22, pedido del
// autor: «se ve tosco, que sea más intuitivo e interactivo»). Arriba, la sesión de hoy («Tarjeta 2 de 5») con su barra y
// las cinco cajas (cada una con cada cuántos días vuelve); al centro, la tarjeta: la pregunta y, al darle la vuelta (clic en
// la tarjeta, Espacio o «Mostrar la ficha»), la cita; «La sabía» (S) la sube una caja y «Repasar luego» (R) la vuelve a la 1,
// y una línea dice adónde fue. Las respuestas se simulan hasta «Guardar el repaso»; al terminar, el resumen del día.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    implicitWidth: 0            // el panel no pide ancho: se lo da el margen (ver `Perezoso` en PanelLateral.qml)
    readonly property var e: studio.estudio
    readonly property var t: e.tarjeta
    readonly property var s: e.sesionRepaso
    readonly property bool hayTarjeta: raiz.t.hay === true
    readonly property bool terminado: !raiz.hayTarjeta && raiz.s.hechas > 0
    contentWidth: availableWidth
    focusPolicy: Qt.StrongFocus

    function mostrar() { if (raiz.hayTarjeta && !raiz.e.mostrada) raiz.e.mostrar() }
    function responder(sabia) { if (raiz.hayTarjeta && raiz.e.mostrada) raiz.e.responder(sabia) }
    // los atajos, con el foco en el panel (un clic en él): no compiten con los de la lectura
    Keys.onSpacePressed: raiz.mostrar()
    Keys.onPressed: evento => {
        if (evento.key === Qt.Key_S || evento.key === Qt.Key_1) { raiz.responder(true); evento.accepted = true }
        else if (evento.key === Qt.Key_R || evento.key === Qt.Key_2) { raiz.responder(false); evento.accepted = true }
    }

    ColumnLayout {
        // los márgenes del margen: el contenido no toca las pestañas ni el borde de la ventana
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

        // ------------------------------------------------------------ la sesión de hoy
        ColumnLayout {
            Layout.fillWidth: true
            visible: raiz.s.total > 0
            spacing: Kirigami.Units.smallSpacing
            RowLayout {
                Layout.fillWidth: true
                QQC2.Label {
                    text: raiz.hayTarjeta ? "Tarjeta " + (raiz.s.hechas + 1) + " de " + raiz.s.total : "Repaso de hoy, hecho"
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                QQC2.Label {
                    visible: raiz.s.hechas > 0
                    text: "✓ " + raiz.s.sabidas + "   ↻ " + raiz.s.luego
                    opacity: 0.75
                    font.features: { "tnum": 1 }
                    QQC2.ToolTip.text: raiz.s.sabidas + " sabidas · " + raiz.s.luego + " para repasar luego"
                    QQC2.ToolTip.visible: zonaCifras.hovered
                    HoverHandler { id: zonaCifras }
                }
            }
            QQC2.ProgressBar {
                Layout.fillWidth: true
                from: 0
                to: Math.max(1, raiz.s.total)
                value: raiz.s.hechas
                Behavior on value { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
            }
        }

        // ------------------------------------------------------------ las cinco cajas de Leitner
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            Repeater {
                model: raiz.e.cajas
                delegate: Rectangle {
                    id: caja
                    required property var modelData
                    readonly property bool actual: raiz.hayTarjeta && (raiz.t.caja || 1) === modelData.caja
                    // la caja de la ficha actual, como lo elegido del esquema de color (EstiloSeleccion, gui-comun 4.4):
                    // teñida con el predeterminado; con «Lliphi Dark», el bloque lleno con el texto resaltado
                    readonly property color tinta: actual ? EstiloSeleccion.texto(Kirigami.Theme.textColor, Kirigami.Theme.highlightedTextColor)
                                                          : Kirigami.Theme.textColor
                    Layout.fillWidth: true
                    implicitHeight: columna.implicitHeight + Kirigami.Units.smallSpacing * 2
                    radius: Kirigami.Units.cornerRadius
                    color: actual ? EstiloSeleccion.fondo(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.22)
                         : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.05)
                    border.width: 1
                    border.color: actual ? Kirigami.Theme.highlightColor
                                : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.12)
                    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                    Accessible.name: "Caja " + modelData.caja + ": " + modelData.n + (modelData.n === 1 ? " ficha" : " fichas")
                    HoverHandler { id: sobreCaja }
                    QQC2.ToolTip.visible: sobreCaja.hovered
                    QQC2.ToolTip.text: "Caja " + modelData.caja + (modelData.dias ? ": vuelve " + (modelData.dias === 1 ? "cada día" : "cada " + modelData.dias + " días") : "")
                                       + (modelData.caja === 1 ? ". Lo nuevo y lo olvidado empieza aquí." : "")
                    ColumnLayout {
                        id: columna
                        anchors.centerIn: parent
                        spacing: 0
                        QQC2.Label { text: caja.modelData.n; color: caja.tinta; font.weight: Font.DemiBold; font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.2; opacity: caja.modelData.n > 0 ? 1 : 0.45; Layout.alignment: Qt.AlignHCenter; font.features: { "tnum": 1 } }
                        QQC2.Label { color: caja.tinta; text: caja.modelData.dias ? (caja.modelData.dias === 1 ? "1 día" : caja.modelData.dias + " días") : "caja " + caja.modelData.caja; opacity: 0.65; font.pointSize: Kirigami.Theme.smallFont.pointSize; Layout.alignment: Qt.AlignHCenter }
                    }
                }
            }
        }

        QQC2.BusyIndicator { visible: raiz.e.cargandoRepaso; running: visible; Layout.alignment: Qt.AlignHCenter }
        QQC2.Label {
            visible: !raiz.hayTarjeta && !raiz.terminado
            text: raiz.e.cargandoRepaso ? "Buscando las fichas de este libro en sus escritos…" : raiz.e.resumenRepaso
            wrapMode: Text.Wrap
            opacity: 0.8
            Layout.fillWidth: true
        }

        // ------------------------------------------------------------ la tarjeta: un clic le da la vuelta
        QQC2.AbstractButton {
            id: tarjeta
            visible: raiz.hayTarjeta
            Layout.fillWidth: true
            hoverEnabled: true
            onClicked: raiz.mostrar()
            Accessible.name: raiz.e.mostrada ? "Ficha: " + (raiz.t.cita || "") : "Pregunta: " + (raiz.t.pregunta || "") + ". Pulse para ver la ficha"
            padding: Kirigami.Units.largeSpacing * 1.5
            background: Kirigami.ShadowedRectangle {
                radius: Kirigami.Units.cornerRadius * 2
                color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor,
                                                               tarjeta.hovered && !raiz.e.mostrada ? 0.09 : 0.05)
                border.width: 1
                border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.14)
                shadow.size: Kirigami.Units.smallSpacing * 2
                shadow.yOffset: 1
                shadow.color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, 2.5), 0.3)
                Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
            }
            contentItem: ColumnLayout {
                spacing: Kirigami.Units.largeSpacing
                RowLayout {
                    Layout.fillWidth: true
                    QQC2.Label {
                        text: [raiz.t.escrito || "", raiz.t.pagina ? "p. " + raiz.t.pagina : ""].filter(x => x).join(" · ")
                        opacity: 0.65
                        font: Kirigami.Theme.smallFont
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    EtiquetaNivel { text: raiz.t.nueva ? "nueva" : "caja " + (raiz.t.caja || 1); nivel: raiz.t.nueva ? "neutro" : "" }
                }
                QQC2.Label {
                    text: raiz.t.pregunta || ""
                    wrapMode: Text.Wrap
                    font.weight: Font.DemiBold
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.12
                    Layout.fillWidth: true
                }
                // el reverso: la cita, que aparece al darle la vuelta
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    visible: raiz.e.mostrada
                    opacity: raiz.e.mostrada ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: Kirigami.Units.longDuration } }
                    Kirigami.Separator { Layout.fillWidth: true }
                    QQC2.Label {
                        text: "«" + (raiz.t.cita || "") + "»"
                        font.italic: true
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                }
                QQC2.Label {
                    visible: !raiz.e.mostrada
                    text: "Recuérdelo antes de mirar · clic o Espacio para ver la ficha"
                    opacity: 0.55
                    font: Kirigami.Theme.smallFont
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }
            }
        }
        // las respuestas, debajo de la tarjeta vuelta
        RowLayout {
            visible: raiz.hayTarjeta
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            BotonPrincipal {
                visible: !raiz.e.mostrada
                text: "Mostrar la ficha"
                icon.name: "view-visible"
                Layout.fillWidth: true
                onClicked: raiz.mostrar()
            }
            BotonPrincipal {
                visible: raiz.e.mostrada
                text: "La sabía"
                icon.name: "dialog-ok"
                Layout.fillWidth: true
                onClicked: raiz.responder(true)
                QQC2.ToolTip.text: "Sube una caja: vuelve más tarde (S)"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                visible: raiz.e.mostrada
                text: "Repasar luego"
                icon.name: "view-refresh"
                Layout.fillWidth: true
                onClicked: raiz.responder(false)
                QQC2.ToolTip.text: "Vuelve a la caja 1: mañana otra vez (R)"
                QQC2.ToolTip.visible: hovered
            }
        }
        QQC2.Label {
            visible: raiz.hayTarjeta && raiz.e.mostrada
            text: "S: la sabía · R: repasar luego"
            opacity: 0.5
            font: Kirigami.Theme.smallFont
            Layout.alignment: Qt.AlignHCenter
        }
        // adónde fue la última respuesta
        QQC2.Label {
            visible: raiz.s.ultima !== "" && !raiz.terminado
            text: (raiz.s.ultimaSabia ? "✓ " : "↻ ") + raiz.s.ultima
            color: raiz.s.ultimaSabia ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.neutralTextColor
            font: Kirigami.Theme.smallFont
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }

        // ------------------------------------------------------------ el día terminado
        Kirigami.PlaceholderMessage {
            visible: raiz.terminado
            Layout.fillWidth: true
            icon.name: "checkmark"
            text: "Repaso de hoy, hecho"
            explanation: raiz.s.sabidas + (raiz.s.sabidas === 1 ? " sabida" : " sabidas") + " y " + raiz.s.luego + " para repasar luego. "
                         + "Guárdelo para que cada ficha vuelva cuando le toca."
        }

        // ------------------------------------------------------------ guardar
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            visible: raiz.e.respondidas > 0
            BotonPrincipal {
                text: "Guardar el repaso"
                icon.name: "document-save"
                Layout.fillWidth: raiz.terminado
                onClicked: raiz.e.guardarRepaso()
            }
            QQC2.Button { text: "Descartar"; icon.name: "edit-undo"; flat: true; onClicked: raiz.e.descartarRepaso() }
            Item { Layout.fillWidth: !raiz.terminado }
        }
        QQC2.Label {
            visible: raiz.e.respondidas > 0 && !raiz.terminado
            text: raiz.e.respondidas + (raiz.e.respondidas === 1 ? " respuesta sin guardar" : " respuestas sin guardar")
            opacity: 0.55
            font: Kirigami.Theme.smallFont
        }
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }
    }
}
