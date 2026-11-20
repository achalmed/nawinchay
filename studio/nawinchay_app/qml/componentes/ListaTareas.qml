// ListaTareas — el plan que dio la IA, para cumplirlo mientras se lee (2026-11-19, pedido del autor): el avance arriba
// («2 de 5 · 15 de 45 min» con su barra) y cada tarea con su casilla redonda, su título (tachado y tenue al cumplirla),
// su detalle y sus minutos; agrupadas por momento (antes, durante, después de leer) cuando lo traen. Un clic la marca
// (`marcada`); queda con la sesión.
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
            QQC2.Label {
                visible: fila.nuevoMomento && !raiz.compacta
                Layout.topMargin: fila.index > 0 ? Kirigami.Units.smallSpacing : 0
                text: raiz.nombreMomento[fila.modelData.momento] || ""
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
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
        }
    }
}
