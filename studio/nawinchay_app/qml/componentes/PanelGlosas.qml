// PanelGlosas.qml — el margen: las glosas del libro de todos los lectores, en el orden del libro. Cada una dice su
// intención, dónde vive (aquí, KOReader, Zotero, Okular, Yachay) y su lugar; lo propio se corrige aquí (nota,
// intención, quitar); lo ajeno se hace propio con «Hacerla mía». El color del borde es el de su intención (un dato).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    spacing: 0

    RowLayout {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.largeSpacing
        Kirigami.Heading { level: 5; text: "Glosas"; Layout.fillWidth: true }
        QQC2.Label { text: lector.glosas.length + (lector.soloHoja ? " de " + lector.totalGlosas : ""); opacity: 0.7 }
        QQC2.ToolButton {
            icon.name: "view-filter"
            checkable: true
            checked: lector.soloHoja
            onToggled: lector.fijarSoloHoja(checked)
            Accessible.name: lector.formato === "pdf" ? "Solo las glosas de esta hoja" : "Solo las de este capítulo"
            QQC2.ToolTip.text: Accessible.name
            QQC2.ToolTip.visible: hovered
        }
    }
    Kirigami.Separator { Layout.fillWidth: true }

    Kirigami.PlaceholderMessage {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: lector.glosas.length === 0
        icon.name: "draw-highlight"
        text: lector.soloHoja ? "Nada anotado en esta parte" : "Nada anotado todavía"
        explanation: "Seleccione un pasaje y elija su intención (Alt+1 a Alt+5)."
    }

    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: lector.glosas.length > 0
        ListView {
            id: lista
            model: lector.glosas
            clip: true
            spacing: Kirigami.Units.smallSpacing
            topMargin: Kirigami.Units.smallSpacing
            delegate: QQC2.ItemDelegate {
                id: glosa
                required property var modelData
                width: ListView.view.width
                onClicked: lector.irAGlosa(modelData.clave)
                Accessible.name: modelData.intencionTexto + ": " + modelData.texto
                contentItem: RowLayout {
                    spacing: Kirigami.Units.smallSpacing
                    Rectangle {
                        Layout.fillHeight: true
                        Layout.preferredWidth: 3
                        color: glosa.modelData.color
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing / 2
                        RowLayout {
                            Layout.fillWidth: true
                            QQC2.Label { text: glosa.modelData.intencionTexto; font.bold: true }
                            QQC2.Label {
                                text: glosa.modelData.dondeVive + (glosa.modelData.pendiente ? " · sin volcar" : "")
                                opacity: 0.7
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            QQC2.Label { text: glosa.modelData.lugar; opacity: 0.7 }
                        }
                        QQC2.Label {
                            text: "«" + glosa.modelData.texto + "»"
                            font.italic: true
                            wrapMode: Text.Wrap
                            maximumLineCount: 4
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                        QQC2.TextArea {
                            visible: glosa.modelData.propia
                            text: glosa.modelData.nota
                            placeholderText: "Nota propia"
                            wrapMode: TextEdit.Wrap
                            Layout.fillWidth: true
                            onEditingFinished: if (text !== glosa.modelData.nota) lector.cambiarNota(glosa.modelData.clave, text)
                            Accessible.name: "Nota de la glosa"
                        }
                        QQC2.Label {
                            visible: glosa.modelData.fichaTexto !== ""
                            text: glosa.modelData.fichaTexto
                            color: glosa.modelData.fichaOk ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.neutralTextColor
                            font: Kirigami.Theme.smallFont
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                        }
                        QQC2.Label {
                            visible: !glosa.modelData.propia && glosa.modelData.nota !== ""
                            text: glosa.modelData.nota
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            visible: glosa.hovered || glosa.activeFocus
                            QQC2.ComboBox {
                                visible: glosa.modelData.propia
                                model: lector.intenciones
                                textRole: "texto"
                                valueRole: "clave"
                                Component.onCompleted: currentIndex = indexOfValue(glosa.modelData.intencion)
                                onActivated: lector.cambiarIntencion(glosa.modelData.clave, currentValue)
                                Accessible.name: "Intención"
                            }
                            Item { Layout.fillWidth: true }
                            QQC2.ToolButton {
                                text: "Fichar"
                                icon.name: "document-new"
                                onClicked: studio.fichador.preparar("textual", glosa.modelData.clave)
                            }
                            QQC2.ToolButton {
                                visible: !glosa.modelData.propia
                                text: "Hacerla mía"
                                icon.name: "list-add"
                                onClicked: lector.hacerMia(glosa.modelData.clave)
                            }
                            QQC2.ToolButton {
                                visible: glosa.modelData.propia
                                icon.name: "edit-delete"
                                onClicked: lector.quitar(glosa.modelData.clave)
                                Accessible.name: "Quitar la glosa"
                                QQC2.ToolTip.text: "Quitar la glosa"
                                QQC2.ToolTip.visible: hovered
                            }
                        }
                    }
                }
            }
        }
    }
    Kirigami.Separator { Layout.fillWidth: true }
    QQC2.Label {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        text: lector.estadoBase
        wrapMode: Text.Wrap
        opacity: 0.7
        font: Kirigami.Theme.smallFont
    }
}
