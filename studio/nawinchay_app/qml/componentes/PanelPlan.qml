// PanelPlan — la pestaña «Plan» (2026-11-20, pedido del autor: «una sección nueva, muy completa»): todo lo que organiza
// la lectura en un solo lugar. Arriba, la hoja de ruta de la obra (sus partes, sacadas del índice, con su estado, sus
// sesiones y «Planificar con la IA»); debajo, el plan de la parte que se lee (las tareas que dio la IA, cada una con su
// manera de cumplirla: escribir aquí, ir al lugar, la técnica de la Guía, su panel). Sin plan, cómo pedirlo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    implicitWidth: 0            // el panel no pide ancho: se lo da el margen (ver `Perezoso` en PanelLateral.qml)
    readonly property var g: studio.guia
    readonly property var ruta: g.ruta
    readonly property var plan: g.tareasEnCurso
    readonly property var parte: (ruta.unidades || [])[ruta.enCurso] || null
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    contentWidth: availableWidth
    QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

    function aLaGuia() { studio.guia.abrirPanel("guia") }
    // el PDF de una parte, listo: en Dolphin, señalado, para arrastrarlo al chat (venga de aquí o de la Guía)
    Connections {
        target: studio.guia
        function onPdfListo(ruta) { aplicacionStudio.escritorio.mostrarEnDolphin(ruta) }
    }

    ColumnLayout {
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing

        Item { implicitHeight: Kirigami.Units.smallSpacing }

        Kirigami.PlaceholderMessage {
            Layout.fillWidth: true
            visible: !studio.lector.abierto
            icon.name: "view-media-playlist"
            text: "Abra un libro para ver su plan"
        }

        // la hoja de ruta de la obra
        RutaObra {
            Layout.fillWidth: true
            visible: raiz.ruta.hay === true
            ruta: raiz.ruta
            onIr: desde => raiz.g.irAUnidad(desde)
            onPlanificar: desde => { raiz.g.planificarUnidad(desde); raiz.aLaGuia() }
            conPdf: studio.lector.formato === "pdf"
            onPdfParaIa: (desde, hasta, titulo) => raiz.g.pdfParaIa(desde, hasta, titulo)
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: studio.lector.abierto && raiz.ruta.hay !== true
            wrapMode: Text.Wrap
            font: Kirigami.Theme.smallFont
            color: Kirigami.Theme.disabledTextColor
            text: "Este libro no trae índice: la hoja de ruta sale del índice. El plan de la IA sí funciona; pídalo en la Guía sobre la obra o una sección."
        }

        // el plan de la parte que se lee
        Rectangle {
            visible: raiz.plan.hay === true
            Layout.fillWidth: true
            implicitHeight: bloquePlan.implicitHeight + Kirigami.Units.largeSpacing * 2
            radius: Kirigami.Units.cornerRadius * 2
            color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.07)
            border.width: 1
            border.color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.35)
            ColumnLayout {
                id: bloquePlan
                anchors.fill: parent
                anchors.margins: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.smallSpacing
                RowLayout {
                    Kirigami.Icon { source: "view-task"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
                    QQC2.Label { text: "Por hacer en esta parte"; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight }
                }
                QQC2.Label {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    font: Kirigami.Theme.smallFont
                    color: Kirigami.Theme.disabledTextColor
                    text: (raiz.parte ? raiz.parte.titulo + " · " : "") + "el plan de «" + (raiz.plan.de || "") + "»"
                }
                ListaTareas {
                    Layout.fillWidth: true
                    tareas: raiz.plan.tareas || []
                    onMarcada: (titulo, hecha) => raiz.g.marcarTarea(raiz.plan.id, titulo, hecha)
                    onEscrita: (titulo, texto) => raiz.g.cumplirEscribiendo(raiz.plan.id, titulo, texto)
                    onIrALugar: lugar => raiz.g.irALugar(lugar)
                    onAbrirPanel: nombre => raiz.g.abrirPanel(nombre)
                    onHacerTecnica: clave => { raiz.g.elegirTecnica(clave); raiz.aLaGuia() }
                }
            }
        }

        // sin plan todavía: cómo pedirlo
        Rectangle {
            visible: studio.lector.abierto && raiz.plan.hay !== true
            Layout.fillWidth: true
            implicitHeight: sinPlan.implicitHeight + Kirigami.Units.largeSpacing * 2
            radius: Kirigami.Units.cornerRadius * 2
            color: "transparent"
            border.width: 1
            border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.18 : 0.14)
            ColumnLayout {
                id: sinPlan
                anchors.fill: parent
                anchors.margins: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label { text: "Aún no hay plan para esta parte"; font.weight: Font.DemiBold }
                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    color: Kirigami.Theme.disabledTextColor
                    text: "La IA arma el plan: qué hacer antes, durante y después de leer, con sus minutos. Escriba para qué lee y cuánto tiempo tiene, copie el prompt, péguelo en su chat y traiga la respuesta."
                }
                BotonPrincipal {
                    text: raiz.parte ? "Planificar «" + raiz.parte.titulo + "»" : "Planificar con la IA"
                    icon.name: "help-hint"
                    Layout.maximumWidth: sinPlan.width
                    onClicked: {
                        if (raiz.parte) raiz.g.planificarUnidad(raiz.parte.desde)
                        else raiz.g.elegirTecnica("sesion")
                        raiz.aLaGuia()
                    }
                }
            }
        }

        Item { implicitHeight: Kirigami.Units.largeSpacing }
    }
}
