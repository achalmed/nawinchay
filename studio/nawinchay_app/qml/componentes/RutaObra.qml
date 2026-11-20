// RutaObra — la hoja de ruta de la obra (2026-11-20, pedido del autor): el plan para terminar de leer y comprender el
// libro entero, sacado de su índice (guia.ruta_de_lectura): cada capítulo con su estado (leído, en curso, pendiente)
// según dónde se lee, sus páginas, las sesiones guiadas hechas en él, «Ir» y «Planificar con la IA» (que va a su
// comienzo y deja elegido el plan de la sesión sobre esa sección). Arriba, el avance de la obra.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

Rectangle {
    id: raiz
    property var ruta: ({ hay: false, unidades: [] })
    property bool desplegada: false             // con muchos capítulos, al principio solo los cercanos al que se lee
    signal ir(int desde)
    signal planificar(int desde)
    signal pdfParaIa(int desde, int hasta, string titulo)
    property bool conPdf: false                 // un PDF: cada parte puede salir sola para adjuntarla al chat
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property var unidades: ruta.unidades || []
    readonly property int enCurso: ruta.enCurso !== undefined ? ruta.enCurso : -1
    // a la vista: todas, o las dos anteriores y las tres siguientes a la que se lee
    readonly property var visibles: desplegada || unidades.length <= 7 ? unidades.map((u, i) => Object.assign({ i: i }, u))
                                    : unidades.map((u, i) => Object.assign({ i: i }, u)).filter(u => Math.abs(u.i - Math.max(0, enCurso)) <= 2 || (enCurso < 0 && u.i < 5))

    implicitHeight: columna.implicitHeight + Kirigami.Units.largeSpacing * 2
    radius: Kirigami.Units.cornerRadius * 2
    color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, oscuro ? 0.05 : 0.035)
    border.width: 1
    border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, oscuro ? 0.12 : 0.10)

    ColumnLayout {
        id: columna
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.fillWidth: true
            Kirigami.Icon { source: "view-media-playlist"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
            QQC2.Label { text: "Hoja de ruta de la obra"; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight }
            QQC2.Label {
                text: (raiz.ruta.leidas || 0) + " de " + (raiz.ruta.total || 0) + " partes"
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
            }
        }
        QQC2.ProgressBar {
            Layout.fillWidth: true
            from: 0; to: Math.max(1, raiz.ruta.hojas || 1)
            value: raiz.ruta.actual || 0
            Accessible.name: "Avance en la obra"
        }

        Repeater {
            model: raiz.visibles
            delegate: QQC2.ItemDelegate {
                id: unidad
                required property var modelData
                readonly property bool aqui: modelData.estado === "en_curso"
                Layout.fillWidth: true
                leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                leftPadding: Kirigami.Units.smallSpacing; rightPadding: Kirigami.Units.smallSpacing
                topPadding: Kirigami.Units.smallSpacing; bottomPadding: Kirigami.Units.smallSpacing
                background: FondoSeleccion { elegida: unidad.aqui; sobre: unidad.hovered; pulsada: unidad.pressed; foco: unidad.visualFocus }
                onClicked: raiz.ir(modelData.desde)
                Accessible.name: modelData.titulo + ({ leida: ", leída", en_curso: ", en curso", pendiente: ", pendiente" }[modelData.estado] || "")
                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing
                    // el estado: ✓ leída, ● en curso, ○ pendiente
                    Rectangle {
                        Layout.alignment: Qt.AlignVCenter
                        implicitWidth: Kirigami.Units.gridUnit * 0.8
                        implicitHeight: implicitWidth
                        radius: width / 2
                        color: unidad.modelData.estado === "leida" ? Kirigami.Theme.positiveTextColor
                             : unidad.aqui ? Kirigami.Theme.highlightColor : "transparent"
                        border.width: 1.5
                        border.color: unidad.modelData.estado === "leida" ? Kirigami.Theme.positiveTextColor
                                    : unidad.aqui ? Kirigami.Theme.highlightColor
                                    : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.45)
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: unidad.modelData.titulo
                            elide: Text.ElideRight
                            font.weight: unidad.aqui ? Font.DemiBold : Font.Normal
                            opacity: unidad.modelData.estado === "leida" ? 0.7 : 1
                        }
                        QQC2.Label {
                            Layout.fillWidth: true
                            elide: Text.ElideRight
                            font: Kirigami.Theme.smallFont
                            color: Kirigami.Theme.disabledTextColor
                            text: [unidad.modelData.pagina ? "p. " + unidad.modelData.pagina : "",
                                   (unidad.modelData.hasta - unidad.modelData.desde + 1) + (unidad.modelData.hasta > unidad.modelData.desde ? " hojas" : " hoja"),
                                   unidad.aqui ? "aquí va" : "",
                                   unidad.modelData.sesiones ? unidad.modelData.sesiones + (unidad.modelData.sesiones === 1 ? " sesión" : " sesiones") : "",
                                   unidad.modelData.plan ? "con plan" : ""].filter(x => x).join(" · ")
                        }
                    }
                    QQC2.ToolButton {
                        visible: raiz.conPdf
                        text: "PDF para la IA"
                        icon.name: "document-export"
                        display: QQC2.AbstractButton.IconOnly
                        enabled: !studio.guia.extrayendo
                        onClicked: raiz.pdfParaIa(unidad.modelData.desde, unidad.modelData.hasta, unidad.modelData.titulo)
                        QQC2.ToolTip.text: "Solo las hojas de esta parte, en un PDF aparte para adjuntarlo al chat (con Raphi, en Descargas; se borra al salir)"
                        QQC2.ToolTip.visible: hovered
                        Accessible.name: "PDF para la IA: " + unidad.modelData.titulo
                    }
                    QQC2.ToolButton {
                        visible: unidad.modelData.estado !== "leida"
                        text: unidad.modelData.plan ? "Replanificar" : "Planificar"
                        icon.name: "help-hint"
                        display: QQC2.AbstractButton.IconOnly
                        onClicked: raiz.planificar(unidad.modelData.desde)
                        QQC2.ToolTip.text: "Planificar esta parte con la IA: va a su comienzo y elige «Plan de la sesión guiada» sobre ella"
                        QQC2.ToolTip.visible: hovered
                        Accessible.name: "Planificar con la IA: " + unidad.modelData.titulo
                    }
                }
            }
        }
        QQC2.Button {
            visible: raiz.unidades.length > 7
            Layout.alignment: Qt.AlignHCenter
            flat: true
            text: raiz.desplegada ? "Ver solo las cercanas" : "Ver las " + raiz.unidades.length + " partes"
            icon.name: raiz.desplegada ? "go-up" : "go-down"
            onClicked: raiz.desplegada = !raiz.desplegada
        }
    }
}
