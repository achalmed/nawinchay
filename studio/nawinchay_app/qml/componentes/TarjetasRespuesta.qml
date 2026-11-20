// TarjetasRespuesta — lo estructurado de la respuesta de la IA (el bloque yaml que pide el prompt; mapa.separar), en
// tarjetas para estudiarlo: lo que captó, lo que faltó y lo que entendió distinto (cada cosa con su lugar), los conceptos
// con su definición, las preguntas para seguir, los temas y las relaciones entre conceptos. Solo lee: lo propuso la IA.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    property var estructura: ({})
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property var e: estructura || {}
    readonly property var nombresTipo: ({ causa: "causa", contrasta: "contrasta con", ejemplifica: "ejemplifica", define: "define",
                                          parte_de: "es parte de", depende_de: "depende de", se_relaciona: "se relaciona con" })
    contentWidth: availableWidth
    QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

    // una tarjeta: fondo apenas distinto, borde tenue, su título con un punto del color del nivel
    component Tarjeta: Rectangle {
        id: tarjeta
        property string titulo: ""
        property string nivel: ""
        default property alias contenido: cuerpo.data
        Layout.fillWidth: true
        implicitHeight: cuerpo.implicitHeight + Kirigami.Units.largeSpacing * 2
        radius: Kirigami.Units.cornerRadius * 2
        color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.05 : 0.035)
        border.width: 1
        border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.12 : 0.10)
        ColumnLayout {
            id: cuerpo
            anchors.fill: parent
            anchors.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.smallSpacing
            RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Rectangle {
                    visible: tarjeta.nivel !== ""
                    implicitWidth: Kirigami.Units.smallSpacing * 2; implicitHeight: implicitWidth; radius: width / 2
                    color: tarjeta.nivel === "positivo" ? Kirigami.Theme.positiveTextColor
                         : tarjeta.nivel === "neutro" ? Kirigami.Theme.neutralTextColor
                         : tarjeta.nivel === "negativo" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.highlightColor
                }
                QQC2.Label { text: tarjeta.titulo; font.weight: Font.DemiBold }
            }
        }
    }
    // una línea con su lugar a la derecha, tenue
    component Linea: RowLayout {
        property string texto: ""
        property string lugar: ""
        Layout.fillWidth: true
        spacing: Kirigami.Units.largeSpacing
        QQC2.Label { text: parent.texto; wrapMode: Text.Wrap; Layout.fillWidth: true }
        QQC2.Label { visible: text !== ""; text: parent.lugar; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; Layout.alignment: Qt.AlignTop }
    }

    ColumnLayout {
        width: raiz.availableWidth
        spacing: Kirigami.Units.largeSpacing

        Kirigami.PlaceholderMessage {
            Layout.fillWidth: true
            visible: !(raiz.e.captado || raiz.e.conceptos)
            text: "Esta respuesta no trajo su bloque para Ñawinchay"
            explanation: "Las tarjetas salen del bloque yaml que el prompt pide al final. La respuesta completa está en «Texto completo»."
        }

        Repeater {
            model: [{ clave: "captado", titulo: "Lo que captó", nivel: "positivo" },
                    { clave: "omitido", titulo: "Lo que faltó", nivel: "neutro" },
                    { clave: "distinto", titulo: "Lo que entendió distinto", nivel: "activo" }]
            delegate: Tarjeta {
                required property var modelData
                visible: (raiz.e[modelData.clave] || []).length > 0
                titulo: modelData.titulo
                nivel: modelData.nivel
                Repeater {
                    model: raiz.e[modelData.clave] || []
                    delegate: Linea { required property var modelData; texto: modelData.texto; lugar: modelData.lugar || "" }
                }
            }
        }

        Tarjeta {
            visible: (raiz.e.conceptos || []).length > 0
            titulo: "Conceptos"
            Repeater {
                model: raiz.e.conceptos || []
                delegate: ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 0
                    RowLayout {
                        QQC2.Label { text: modelData.termino; font.weight: Font.DemiBold; Layout.fillWidth: true; wrapMode: Text.Wrap }
                        QQC2.Label { visible: text !== ""; text: modelData.lugar || ""; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor }
                    }
                    QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; text: modelData.definicion || ""; visible: text !== ""; opacity: 0.85 }
                }
            }
        }

        Tarjeta {
            visible: (raiz.e.preguntas || []).length > 0
            titulo: "Para seguir pensando"
            Repeater {
                model: raiz.e.preguntas || []
                delegate: QQC2.Label { required property string modelData; required property int index
                                       Layout.fillWidth: true; wrapMode: Text.Wrap; text: (index + 1) + ". " + modelData }
            }
        }

        Tarjeta {
            visible: (raiz.e.relaciones || []).length > 0 || (raiz.e.etiquetas || []).length > 0
            titulo: "Temas y relaciones"
            Flow {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing
                Repeater {
                    model: raiz.e.etiquetas || []
                    delegate: EtiquetaNivel { required property string modelData; text: modelData; nivel: "activo" }
                }
            }
            Repeater {
                model: raiz.e.relaciones || []
                delegate: QQC2.Label {
                    required property var modelData
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    textFormat: Text.StyledText
                    text: "<b>" + modelData.de + "</b> " + (raiz.nombresTipo[modelData.tipo] || modelData.tipo) + " <b>" + modelData.a + "</b>"
                }
            }
        }
        Item { Layout.preferredHeight: Kirigami.Units.largeSpacing }
    }
}
