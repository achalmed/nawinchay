// ListaTareas — el plan que dio la IA, para cumplirlo mientras se lee (2026-11-19, pedido del autor): el avance arriba
// («2 de 5 · 15 de 45 min» con su barra) y cada tarea con su casilla redonda, su título (tachado y tenue al cumplirla),
// su detalle y sus minutos; agrupadas por momento (antes, durante, después de leer) cuando lo traen. Un clic en la
// casilla la marca (`marcada`). Cada tarea pendiente trae además CÓMO cumplirla aquí mismo, según su `accion`:
// escribir (un campo: al guardar se marca sola y lo escrito va en el prompt siguiente), leer (ir a su lugar), glosar y
// fichar (ir al lugar y lo que se hace en la barra), repasar y obra (abrir su panel).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz
    property var tareas: []
    property bool compacta: false
    signal marcada(string titulo, bool hecha)
    signal escrita(string titulo, string texto)
    signal irALugar(string lugar)
    signal abrirPanel(string nombre)
    signal hacerTecnica(string clave)
    readonly property int hechas: tareas.filter(t => t.hecha).length
    readonly property int minutos: tareas.reduce((a, t) => a + (t.minutos || 0), 0)
    readonly property int minutosHechos: tareas.reduce((a, t) => a + (t.hecha ? (t.minutos || 0) : 0), 0)
    readonly property var nombreMomento: ({ antes: "Antes de leer", durante: "Mientras lee", despues: "Después de leer" })
    spacing: Kirigami.Units.smallSpacing

    // el avance
    RowLayout {
        Layout.fillWidth: true
        spacing: Kirigami.Units.largeSpacing
        QQC2.ProgressBar {
            Layout.fillWidth: true
            from: 0; to: Math.max(1, raiz.tareas.length)
            value: raiz.hechas
            Accessible.name: "Avance del plan"
        }
        QQC2.Label {
            font: Kirigami.Theme.smallFont
            color: raiz.hechas === raiz.tareas.length && raiz.tareas.length > 0 ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.disabledTextColor
            text: raiz.hechas === raiz.tareas.length && raiz.tareas.length > 0 ? "¡Plan cumplido!"
                  : raiz.hechas + " de " + raiz.tareas.length + (raiz.minutos > 0 ? " · " + raiz.minutosHechos + " de " + raiz.minutos + " min" : "")
        }
    }

    Repeater {
        model: raiz.tareas
        delegate: ColumnLayout {
            id: fila
            required property var modelData
            required property int index
            readonly property bool nuevoMomento: (modelData.momento || "") !== "" && (index === 0 || raiz.tareas[index - 1].momento !== modelData.momento)
            Layout.fillWidth: true
            spacing: 0
            // la cabecera de un momento, como los grupos de la Técnica: su número, su nombre, cuántas y una raya
            RowLayout {
                visible: fila.nuevoMomento
                Layout.fillWidth: true
                Layout.topMargin: fila.index > 0 ? Kirigami.Units.largeSpacing : Kirigami.Units.smallSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing / 2
                spacing: Kirigami.Units.smallSpacing * 1.5
                Rectangle {
                    implicitWidth: Kirigami.Units.gridUnit * 1.1
                    implicitHeight: implicitWidth
                    radius: width / 2
                    color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.16)
                    border.width: 1
                    border.color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.6)
                    QQC2.Label { anchors.centerIn: parent; text: ({ antes: 1, durante: 2, despues: 3 })[fila.modelData.momento] || "·"; font: Kirigami.Theme.smallFont }
                }
                QQC2.Label { text: raiz.nombreMomento[fila.modelData.momento] || ""; font.weight: Font.DemiBold }
                QQC2.Label {
                    text: { const n = raiz.tareas.filter(t => t.momento === fila.modelData.momento); return n.filter(t => t.hecha).length + "/" + n.length }
                    font: Kirigami.Theme.smallFont
                    color: Kirigami.Theme.disabledTextColor
                }
                Kirigami.Separator { Layout.fillWidth: true; Layout.alignment: Qt.AlignVCenter }
            }
            QQC2.ItemDelegate {
                id: tarea
                Layout.fillWidth: true
                leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                leftPadding: Kirigami.Units.smallSpacing; rightPadding: Kirigami.Units.smallSpacing
                topPadding: Kirigami.Units.smallSpacing; bottomPadding: Kirigami.Units.smallSpacing
                background: FondoSeleccion { conMarca: false; sobre: tarea.hovered; pulsada: tarea.pressed; foco: tarea.visualFocus }
                onClicked: raiz.marcada(fila.modelData.titulo, !fila.modelData.hecha)
                Accessible.name: fila.modelData.titulo + (fila.modelData.hecha ? ", cumplida" : ", por hacer")
                QQC2.ToolTip.text: fila.modelData.hecha ? "Desmarcar" : "Marcar como cumplida"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay * 2
                contentItem: RowLayout {
                    spacing: Kirigami.Units.largeSpacing
                    // la casilla redonda: vacía, o llena del color positivo con su marca
                    Rectangle {
                        Layout.alignment: Qt.AlignTop
                        Layout.topMargin: 2
                        implicitWidth: Kirigami.Units.gridUnit
                        implicitHeight: implicitWidth
                        radius: width / 2
                        color: fila.modelData.hecha ? Kirigami.Theme.positiveTextColor : "transparent"
                        border.width: 1.5
                        border.color: fila.modelData.hecha ? Kirigami.Theme.positiveTextColor
                                    : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.45)
                        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                        Repeater {          // la marca ✓, dibujada (no depende del tema de iconos)
                            model: fila.modelData.hecha ? [[0.28, 0.52, 0.42, 0.66, 45], [0.42, 0.66, 0.74, 0.34, -45]] : []
                            delegate: Rectangle {
                                required property var modelData
                                readonly property real largo: Math.hypot((modelData[2] - modelData[0]) * parent.width, (modelData[3] - modelData[1]) * parent.height)
                                x: (modelData[0] + modelData[2]) / 2 * parent.width - largo / 2
                                y: (modelData[1] + modelData[3]) / 2 * parent.height - 1
                                width: largo; height: 2; radius: 1
                                rotation: Math.atan2((modelData[3] - modelData[1]), (modelData[2] - modelData[0])) * 180 / Math.PI
                                antialiasing: true
                                color: Kirigami.Theme.backgroundColor
                            }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        QQC2.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.Wrap
                            text: fila.modelData.titulo
                            font.strikeout: fila.modelData.hecha
                            font.weight: fila.modelData.hecha ? Font.Normal : Font.DemiBold
                            opacity: fila.modelData.hecha ? 0.6 : 1
                        }
                        QQC2.Label {
                            Layout.fillWidth: true
                            visible: text !== "" && !raiz.compacta
                            wrapMode: Text.Wrap
                            text: fila.modelData.detalle || ""
                            font: Kirigami.Theme.smallFont
                            color: Kirigami.Theme.disabledTextColor
                        }
                    }
                    EtiquetaNivel {
                        visible: (fila.modelData.minutos || 0) > 0
                        Layout.alignment: Qt.AlignTop
                        text: fila.modelData.minutos + " min"
                        nivel: fila.modelData.hecha ? "positivo" : ""
                    }
                }
            }

            // cómo cumplirla aquí (2026-11-20): lo escrito, el campo para escribir o el botón que lleva a hacerlo
            ColumnLayout {
                id: accion
                readonly property string tipo: fila.modelData.accion || "otra"
                property bool escribiendo: false
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.gridUnit + Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.smallSpacing
                // lo ya escrito
                Rectangle {
                    visible: (fila.modelData.escrito || "") !== "" && !accion.escribiendo
                    Layout.fillWidth: true
                    implicitHeight: escrito.implicitHeight + Kirigami.Units.smallSpacing * 2
                    radius: Kirigami.Units.cornerRadius
                    color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.positiveTextColor, 0.12)
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: Kirigami.Units.smallSpacing
                        anchors.leftMargin: Kirigami.Units.largeSpacing
                        QQC2.Label { id: escrito; Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.StyledText; text: "<b>Usted:</b> " + (fila.modelData.escrito || "") }
                        QQC2.ToolButton { text: "Cambiar"; icon.name: "document-edit"; display: QQC2.AbstractButton.IconOnly
                                          onClicked: { accion.escribiendo = true; campo.text = fila.modelData.escrito } }
                    }
                }
                // el campo para escribir: siempre a la vista en una tarea de escribir pendiente
                ColumnLayout {
                    visible: accion.tipo === "escribir" && ((!fila.modelData.hecha && (fila.modelData.escrito || "") === "") || accion.escribiendo)
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    QQC2.TextArea {
                        id: campo
                        Layout.fillWidth: true
                        Layout.minimumHeight: Kirigami.Units.gridUnit * 2.5
                        wrapMode: TextEdit.Wrap
                        placeholderText: "Escriba aquí…"
                        Accessible.name: "Lo que escribe para: " + fila.modelData.titulo
                    }
                    RowLayout {
                        QQC2.Label { Layout.fillWidth: true; text: "Al guardar se marca sola; la IA lo verá en el próximo prompt."; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; wrapMode: Text.Wrap }
                        BotonPrincipal {
                            text: "Guardar"
                            enabled: campo.text.trim() !== ""
                            onClicked: { raiz.escrita(fila.modelData.titulo, campo.text); accion.escribiendo = false; campo.text = "" }
                        }
                    }
                }
                // la técnica de la Guía que cumple la tarea (2026-11-20): el plan y las técnicas son lo mismo
                RowLayout {
                    visible: !fila.modelData.hecha && (fila.modelData.tecnica || "") !== ""
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    QQC2.Button {
                        text: fila.modelData.tecnicaActual ? "Técnica elegida" : "Hacer con la Guía"
                        icon.name: "help-hint"
                        enabled: !fila.modelData.tecnicaActual
                        onClicked: raiz.hacerTecnica(fila.modelData.tecnica)
                        QQC2.ToolTip.text: "Elige «" + (fila.modelData.tecnicaTitulo || "") + "» en la Guía: escriba lo suyo y copie su prompt"
                        QQC2.ToolTip.visible: hovered
                    }
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: fila.modelData.tecnicaTitulo || ""
                        font: Kirigami.Theme.smallFont
                        color: Kirigami.Theme.disabledTextColor
                        elide: Text.ElideRight
                    }
                }
                // ir a hacerlo: el lugar, el panel o lo que se hace en la barra
                RowLayout {
                    visible: !fila.modelData.hecha && accion.tipo !== "escribir" && accion.tipo !== "otra"
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    QQC2.Button {
                        visible: (fila.modelData.lugar || "") !== "" && ["leer", "glosar", "fichar"].indexOf(accion.tipo) >= 0
                        readonly property string lugar: String(fila.modelData.lugar || "").replace(/(\d)?\s*¶\s*(\d+)/g, (m, d, n) => d ? d + ", párr. " + n : " párr. " + n)
                        readonly property string comienzo: lugar.split(/\s*[–-]\s*(?=p\.|hoja|párr)/)[0]
                        text: "Ir a " + comienzo
                        icon.name: "go-jump"
                        onClicked: raiz.irALugar(fila.modelData.lugar)
                        QQC2.ToolTip.text: comienzo !== lugar ? "Lleva al comienzo del tramo: " + lugar : "Lleva a ese lugar del libro"
                        QQC2.ToolTip.visible: hovered
                    }
                    QQC2.Button {
                        visible: accion.tipo === "repasar" || accion.tipo === "obra"
                        text: accion.tipo === "obra" ? "Abrir la ficha de obra" : "Abrir el repaso"
                        icon.name: accion.tipo === "obra" ? "document-edit" : "view-refresh"
                        onClicked: raiz.abrirPanel(accion.tipo === "obra" ? "obra" : "repaso")
                    }
                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: text !== ""
                        wrapMode: Text.Wrap
                        font: Kirigami.Theme.smallFont
                        color: Kirigami.Theme.disabledTextColor
                        text: accion.tipo === "glosar" ? "Seleccione el pasaje y elija su intención en la barra (Cita, Concepto, Duda…). Luego marque la tarea."
                            : accion.tipo === "fichar" ? "Seleccione la cita y pulse «Fichar» en la barra. Luego marque la tarea."
                            : accion.tipo === "leer" ? "Lea y, al terminar, marque la tarea."
                            : ""
                    }
                }
            }
        }
    }
}
