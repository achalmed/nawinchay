// BarraAnotar.qml — aparece con una selección: el pasaje y las cinco intenciones (cita, paráfrasis, dato, concepto,
// duda; Alt+1 a Alt+5 en el menú Anotar), «Nota…» y «Copiar». El punto de color de cada intención es un dato.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.Pane {
    id: raiz
    readonly property var lector: studio.lector
    padding: Kirigami.Units.smallSpacing
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    background: Rectangle {
        color: Kirigami.Theme.backgroundColor
        radius: Kirigami.Units.cornerRadius
        border.color: Kirigami.Theme.disabledTextColor
        border.width: 1
    }

    contentItem: Flow {
        spacing: Kirigami.Units.smallSpacing
        Repeater {
            model: lector.intenciones
            delegate: QQC2.ToolButton {
                required property var modelData
                onClicked: lector.anotar(modelData.clave)
                Accessible.name: "Anotar como " + modelData.texto
                QQC2.ToolTip.text: modelData.atajo
                QQC2.ToolTip.visible: hovered
                contentItem: RowLayout {
                    spacing: Kirigami.Units.smallSpacing
                    Rectangle { width: Kirigami.Units.smallSpacing * 2; height: width; radius: width / 2; color: modelData.color }
                    QQC2.Label { text: modelData.texto }
                }
            }
        }
        Kirigami.Separator { height: Kirigami.Units.gridUnit * 1.5 }
        QQC2.ToolButton { text: "Nota…"; icon.name: "document-edit"; onClicked: studio.acciones.accion("anotar.nota").disparar() }
        QQC2.ToolButton { text: "Fichar…"; icon.name: "document-new"; onClicked: studio.acciones.accion("anotar.fichar").disparar() }
        QQC2.ToolButton { text: "Definir"; icon.name: "accessories-dictionary"; visible: lector.seleccionTexto.split(" ").length <= 3; onClicked: studio.acciones.accion("anotar.definir").disparar() }
        QQC2.ToolButton { text: "Copiar"; icon.name: "edit-copy"; onClicked: studio.acciones.accion("anotar.copiar").disparar() }
        QQC2.ToolButton {
            id: botonGuia
            text: "Guía"
            icon.name: "help-hint"
            onClicked: menuGuia.popup(botonGuia, 0, botonGuia.height)
            QQC2.ToolTip.text: "Copiar el prompt de una técnica sobre este pasaje"
            QQC2.ToolTip.visible: hovered
            QQC2.Menu {
                id: menuGuia
                QQC2.MenuItem { text: "Explicar el pasaje (después de intentarlo)"; onTriggered: studio.acciones.accion("guia.explicar").disparar() }
                QQC2.MenuItem { text: "Palabras desconocidas"; onTriggered: studio.acciones.accion("guia.vocabulario").disparar() }
                QQC2.MenuItem { text: "Leer en inglés u otra lengua"; onTriggered: studio.acciones.accion("guia.otra_lengua").disparar() }
                QQC2.MenuItem { text: "Este párrafo: predecir, preguntar, aclarar"; onTriggered: studio.acciones.accion("guia.parrafo").disparar() }
            }
        }
        QQC2.ToolButton {
            icon.name: "dialog-close"
            onClicked: lector.limpiarSeleccion()
            Accessible.name: "Soltar la selección"
        }
    }
}
