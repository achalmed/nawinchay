// TarjetasRespuesta — lo estructurado de la respuesta de la IA (el bloque yaml que pide el prompt; mapa.separar), en
// tarjetas para estudiarlo: lo que captó, lo que faltó y lo que entendió distinto (cada cosa con su lugar), los conceptos
// con su definición, lo que conviene fichar (con «Ir al pasaje»), las preguntas para seguir, los temas y las relaciones.
// Interactivas (2026-11-19, pedido del autor): lo que faltó, lo entendido distinto y cada pregunta se responden aquí
// (`respondido`); la respuesta queda con la sesión y va en el prompt siguiente. «¶N» se lee «párr. N».
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    property var estructura: ({})
    signal respondido(string clave, string pregunta, string texto)
    signal irAPasaje(string texto)
    signal tareaMarcada(string titulo, bool hecha)
    signal tareaEscrita(string titulo, string texto)
    signal irALugar(string lugar)
    signal abrirPanel(string nombre)
    signal hacerTecnica(string clave)
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property var e: estructura || {}
    readonly property var nombresTipo: ({ causa: "causa", contrasta: "contrasta con", ejemplifica: "ejemplifica", define: "define",
                                          parte_de: "es parte de", depende_de: "depende de", se_relaciona: "se relaciona con" })
    contentWidth: availableWidth
    QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff

    // «hoja 1 ¶3» → «hoja 1, párr. 3»: el calderón no se entiende a simple vista
    function legible(t) { return String(t || "").replace(/(\d)?\s*¶\s*(\d+)/g, (m, d, n) => d ? d + ", párr. " + n : " párr. " + n).trim() }
    function respuestaDe(clave, pregunta) {
        const r = (raiz.e.respuestas || []).find(x => x.clave === clave && x.pregunta === pregunta)
        return r ? r.texto : ""
    }

    // una tarjeta: fondo apenas distinto, borde tenue, su título con un punto del color del nivel
    component Tarjeta: Rectangle {
        id: tarjeta
        property string titulo: ""
        property string nivel: ""
        property string ayuda: ""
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
                QQC2.Label { visible: tarjeta.ayuda !== ""; text: tarjeta.ayuda; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; Layout.fillWidth: true; elide: Text.ElideRight }
            }
        }
    }

    // una línea con su lugar a la derecha y, si `clave`, su «Responder»: un campo para contestar y lo ya contestado
    component Linea: ColumnLayout {
        id: linea
        property string texto: ""
        property string lugar: ""
        property string clave: ""
        readonly property string respuesta: clave !== "" ? raiz.respuestaDe(clave, texto) : ""
        property bool respondiendo: false
        Layout.fillWidth: true
        spacing: Kirigami.Units.smallSpacing / 2
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing
            QQC2.Label { text: raiz.legible(linea.texto); wrapMode: Text.Wrap; Layout.fillWidth: true }
            QQC2.Label { visible: text !== ""; text: raiz.legible(linea.lugar); font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; Layout.alignment: Qt.AlignTop }
            QQC2.ToolButton {
                visible: linea.clave !== "" && !linea.respondiendo
                text: linea.respuesta !== "" ? "Cambiar" : "Responder"
                icon.name: "document-edit"
                display: QQC2.AbstractButton.TextBesideIcon
                font: Kirigami.Theme.smallFont
                Layout.alignment: Qt.AlignTop
                onClicked: { linea.respondiendo = true; campo.text = linea.respuesta; campo.forceActiveFocus() }
                QQC2.ToolTip.text: "Su respuesta queda con la sesión y la IA la verá en el próximo prompt"
                QQC2.ToolTip.visible: hovered
            }
        }
        // lo ya respondido
        Rectangle {
            visible: linea.respuesta !== "" && !linea.respondiendo
            Layout.fillWidth: true
            implicitHeight: dicha.implicitHeight + Kirigami.Units.smallSpacing * 2
            radius: Kirigami.Units.cornerRadius
            color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.positiveTextColor, 0.12)
            QQC2.Label {
                id: dicha
                anchors.fill: parent
                anchors.margins: Kirigami.Units.smallSpacing
                anchors.leftMargin: Kirigami.Units.largeSpacing
                wrapMode: Text.Wrap
                textFormat: Text.StyledText
                text: "<b>Usted:</b> " + linea.respuesta
            }
        }
        // el campo para responder
        RowLayout {
            visible: linea.respondiendo
            Layout.fillWidth: true
            QQC2.TextField {
                id: campo
                Layout.fillWidth: true
                placeholderText: "Su respuesta…"
                onAccepted: { raiz.respondido(linea.clave, linea.texto, text); linea.respondiendo = false }
                Keys.onEscapePressed: linea.respondiendo = false
            }
            BotonPrincipal {
                text: "Guardar"
                onClicked: { raiz.respondido(linea.clave, linea.texto, campo.text); linea.respondiendo = false }
            }
        }
    }

    ColumnLayout {
        width: raiz.availableWidth
        spacing: Kirigami.Units.largeSpacing

        Kirigami.PlaceholderMessage {
            Layout.fillWidth: true
            visible: !(raiz.e.captado || raiz.e.conceptos || raiz.e.tareas)
            text: "Esta respuesta no trajo su bloque para Ñawinchay"
            explanation: "Las tarjetas salen del bloque yaml que el prompt pide al final. La respuesta completa está en «Texto completo»."
        }

        // el plan, primero: lo que hay que hacer, para cumplirlo
        Tarjeta {
            visible: (raiz.e.tareas || []).length > 0
            titulo: "Su plan"
            ayuda: "márquelo mientras avanza; también está en la pestaña Plan"
            ListaTareas {
                Layout.fillWidth: true
                tareas: studio.guia.tareasDe(raiz.e)
                onMarcada: (titulo, hecha) => raiz.tareaMarcada(titulo, hecha)
                onEscrita: (titulo, texto) => raiz.tareaEscrita(titulo, texto)
                onIrALugar: lugar => raiz.irALugar(lugar)
                onAbrirPanel: nombre => raiz.abrirPanel(nombre)
                onHacerTecnica: clave => raiz.hacerTecnica(clave)
            }
        }

        Repeater {
            model: [{ clave: "captado", titulo: "Lo que captó", nivel: "positivo", responder: false, ayuda: "" },
                    { clave: "omitido", titulo: "Lo que faltó", nivel: "neutro", responder: true, ayuda: "complételo con «Responder»" },
                    { clave: "distinto", titulo: "Lo que entendió distinto", nivel: "activo", responder: true, ayuda: "aclárelo con «Responder»" }]
            delegate: Tarjeta {
                id: grupo
                required property var modelData
                visible: (raiz.e[modelData.clave] || []).length > 0
                titulo: modelData.titulo
                nivel: modelData.nivel
                ayuda: modelData.ayuda
                Repeater {
                    model: raiz.e[grupo.modelData.clave] || []
                    delegate: Linea { required property var modelData; texto: modelData.texto; lugar: modelData.lugar || ""
                                      clave: grupo.modelData.responder ? grupo.modelData.clave : "" }
                }
            }
        }

        // los conceptos (2026-11-20): cada uno su ficha en una rejilla (dos columnas si cabe): el término con su marca de
        // acento, la definición y su lugar, que lleva a la hoja
        Tarjeta {
            visible: (raiz.e.conceptos || []).length > 0
            titulo: "Conceptos"
            ayuda: (raiz.e.conceptos || []).length + ((raiz.e.conceptos || []).length === 1 ? " término" : " términos")
            GridLayout {
                id: rejilla
                Layout.fillWidth: true
                columns: width > Kirigami.Units.gridUnit * 30 ? 2 : 1
                columnSpacing: Kirigami.Units.smallSpacing * 2
                rowSpacing: Kirigami.Units.smallSpacing * 2
                Repeater {
                    model: raiz.e.conceptos || []
                    delegate: Rectangle {
                        id: ficha
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 1
                        implicitHeight: contenidoFicha.implicitHeight + Kirigami.Units.largeSpacing * 2
                        radius: Kirigami.Units.cornerRadius * 1.5
                        color: sobreFicha.hovered ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.10)
                                                 : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.06 : 0.04)
                        border.width: 1
                        border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.14 : 0.11)
                        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                        HoverHandler { id: sobreFicha }
                        Rectangle {          // la marca de acento a la izquierda
                            anchors.left: parent.left
                            anchors.top: parent.top
                            anchors.bottom: parent.bottom
                            anchors.margins: Kirigami.Units.largeSpacing
                            anchors.leftMargin: Kirigami.Units.smallSpacing * 1.5
                            width: Kirigami.Units.smallSpacing * 0.75
                            radius: width / 2
                            color: Kirigami.Theme.highlightColor
                        }
                        ColumnLayout {
                            id: contenidoFicha
                            anchors.fill: parent
                            anchors.margins: Kirigami.Units.largeSpacing
                            anchors.leftMargin: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing * 1.5
                            spacing: Kirigami.Units.smallSpacing
                            QQC2.Label {
                                Layout.fillWidth: true
                                text: ficha.modelData.termino
                                wrapMode: Text.Wrap
                                font.weight: Font.DemiBold
                                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.08
                            }
                            QQC2.Label {
                                Layout.fillWidth: true
                                visible: text !== ""
                                text: raiz.legible(ficha.modelData.definicion)
                                wrapMode: Text.Wrap
                                lineHeight: 1.15
                                color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor, 0.12)
                            }
                            Item { Layout.fillHeight: true }
                            // su lugar: un enlace a la hoja
                            QQC2.AbstractButton {
                                id: lugarFicha
                                visible: (ficha.modelData.lugar || "") !== ""
                                hoverEnabled: true
                                Layout.alignment: Qt.AlignLeft
                                onClicked: raiz.irALugar(ficha.modelData.lugar)
                                Accessible.name: "Ir a " + raiz.legible(ficha.modelData.lugar)
                                QQC2.ToolTip.text: "Ir a ese lugar del libro"
                                QQC2.ToolTip.visible: hovered
                                leftPadding: Kirigami.Units.smallSpacing * 1.5; rightPadding: Kirigami.Units.smallSpacing * 1.5
                                topPadding: 2; bottomPadding: 2
                                background: Rectangle {
                                    radius: height / 2
                                    color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.linkColor, lugarFicha.hovered ? 0.22 : 0.10)
                                }
                                contentItem: QQC2.Label {
                                    text: "↗ " + raiz.legible(ficha.modelData.lugar)
                                    font: Kirigami.Theme.smallFont
                                    color: Kirigami.Theme.linkColor
                                }
                            }
                        }
                    }
                }
            }
        }

        // lo que conviene fichar: cada cita con su tipo, para qué sirve e «Ir al pasaje» (la selección queda lista para «Fichar»)
        Tarjeta {
            visible: (raiz.e.citas || []).length > 0
            titulo: "Para fichar"
            ayuda: "«Ir al pasaje» lo deja seleccionado: luego «Fichar» en la barra"
            Repeater {
                model: raiz.e.citas || []
                delegate: ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing / 2
                    RowLayout {
                        Layout.fillWidth: true
                        EtiquetaNivel { text: modelData.tipo === "parafrasis" ? "paráfrasis" : "cita textual"; nivel: modelData.tipo === "parafrasis" ? "positivo" : "activo"; Layout.alignment: Qt.AlignTop }
                        QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; font.italic: true; text: "«" + modelData.texto + "»" }
                        QQC2.Label { visible: text !== ""; text: raiz.legible(modelData.lugar); font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; Layout.alignment: Qt.AlignTop }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; visible: text !== ""; text: modelData.por_que || ""; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor }
                        QQC2.ToolButton {
                            text: "Ir al pasaje"
                            icon.name: "go-jump"
                            font: Kirigami.Theme.smallFont
                            onClicked: raiz.irAPasaje(modelData.texto)
                        }
                    }
                }
            }
        }

        Tarjeta {
            visible: (raiz.e.preguntas || []).length > 0
            titulo: "Para seguir pensando"
            ayuda: "respóndalas aquí"
            Repeater {
                model: raiz.e.preguntas || []
                delegate: Linea { required property string modelData; required property int index
                                  texto: (index + 1) + ". " + modelData; clave: "pregunta" }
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
