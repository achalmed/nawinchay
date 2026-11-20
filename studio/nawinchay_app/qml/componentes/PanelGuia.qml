// PanelGuia.qml — la lectura guiada por prompt: el tipo de documento, la técnica (antes, mientras y después de leer, y
// el cierre), la unidad (el pasaje, la hoja, la sección o el capítulo, la obra), lo que escribe quien lee antes de
// pedir nada, «Copiar el prompt», «Pegar lo de la IA» (marcado y por cotejar), «Guardar la sesión» en el diario y lo
// que sigue en el flujo. Las sesiones del libro, debajo. QML no escribe: todo va por `studio.guia`.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    readonly property var g: studio.guia
    property bool promptCopiado: false          // tras «Copiar el prompt»: los tres pasos y la caja de la respuesta
    Connections {          // también cuando se copia desde la barra de la selección (el menú «Guía», Ctrl+Alt+E)
        target: raiz.g
        function onAviso(texto, nivel) { if (texto.indexOf("Prompt copiado") === 0) raiz.promptCopiado = true }
    }
    contentWidth: availableWidth

    ColumnLayout {
        // los márgenes del margen: el contenido no toca las pestañas ni el borde de la ventana
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            opacity: 0.7
            font: Kirigami.Theme.smallFont
            text: "Usted lee; la IA pregunta, aclara y contrasta. Escriba primero lo suyo y después copie el prompt."
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true
            QQC2.ComboBox {
                Kirigami.FormData.label: "Documento:"
                Layout.fillWidth: true
                model: raiz.g.perfiles
                textRole: "titulo"
                currentIndex: raiz.g.indicePerfil
                onActivated: (i) => raiz.g.elegirPerfil(raiz.g.perfiles[i].clave)
                Accessible.name: "Tipo de documento"
            }
            QQC2.Label {
                visible: raiz.g.perfilSugerido
                text: "sugerido por el título"
                opacity: 0.7
                font: Kirigami.Theme.smallFont
            }
        }

        Kirigami.Heading { level: 4; text: "Técnica" }
        ListView {
            id: lista
            Layout.fillWidth: true
            Layout.preferredHeight: contentHeight
            interactive: false
            model: raiz.g.tecnicas
            section.property: "momentoTexto"
            section.delegate: Kirigami.ListSectionHeader {
                required property string section
                width: lista.width
                text: section
            }
            delegate: QQC2.ItemDelegate {
                id: tecnica
                required property var modelData
                readonly property bool elegida: modelData.clave === raiz.g.tecnica
                width: lista.width
                onClicked: raiz.g.elegirTecnica(modelData.clave)
                Accessible.name: modelData.momentoTexto + ": " + modelData.titulo + (elegida ? ", elegida" : "")
                leftPadding: Kirigami.Units.largeSpacing
                // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
                // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
                leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                topPadding: Kirigami.Units.smallSpacing * 2; bottomPadding: Kirigami.Units.smallSpacing * 2
                background: FondoSeleccion { elegida: tecnica.elegida; sobre: tecnica.hovered; pulsada: tecnica.pressed; foco: tecnica.visualFocus }
                // el título entero en dos líneas a lo más (antes se cortaba a media frase)
                contentItem: QQC2.Label {
                    text: tecnica.modelData.titulo
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    font.weight: tecnica.elegida ? Font.DemiBold : Font.Normal
                }
            }
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true
            QQC2.ComboBox {
                Kirigami.FormData.label: "Sobre:"
                Layout.fillWidth: true
                model: raiz.g.unidades
                textRole: "texto"
                currentIndex: raiz.g.indiceUnidad
                enabled: count > 0
                onActivated: (i) => raiz.g.elegirUnidad(raiz.g.unidades[i].clave)
                Accessible.name: "Unidad que se lee"
            }
        }

        QQC2.TextArea {
            id: propio
            Layout.fillWidth: true
            Layout.minimumHeight: Kirigami.Units.gridUnit * 5
            placeholderText: raiz.g.tecnicaDatos.pide || ""
            wrapMode: TextEdit.Wrap
            text: raiz.g.propio
            onEditingFinished: raiz.g.fijarPropio(text)
            Accessible.name: "Lo que escribe quien lee"
        }

        Flow {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            BotonPrincipal {
                text: "Copiar el prompt"
                icon.name: "edit-copy"
                onClicked: { raiz.g.fijarPropio(propio.text); raiz.g.copiarPrompt(); raiz.promptCopiado = true }
                QQC2.ToolTip.text: "Ctrl+Alt+G"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                text: "Pegar la respuesta"
                icon.name: "edit-paste"
                onClicked: { raiz.promptCopiado = true; raiz.g.pegarDeLaIa() }
                QQC2.ToolTip.text: "Pega en la caja de abajo lo que respondió la IA (cópielo antes en su chat)"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                text: "Guardar la sesión"
                icon.name: "document-save"
                enabled: propio.text.trim() !== "" || raiz.g.respuesta !== ""
                onClicked: raiz.g.guardarSesion(propio.text)
            }
        }

        // 2026-11-19: el camino de ida y vuelta con la IA, dicho en tres pasos, y la caja donde va su respuesta
        QQC2.Label {
            Layout.fillWidth: true
            visible: raiz.promptCopiado && raiz.g.respuesta === ""
            wrapMode: Text.Wrap
            textFormat: Text.StyledText
            text: "<b>1.</b> Pegue el prompt en su chat de IA (Ctrl+V) y envíelo.<br><b>2.</b> Copie lo que responda la IA.<br>"
                  + "<b>3.</b> Péguelo en la caja de abajo (Ctrl+V) o con «Pegar la respuesta»."
        }
        QQC2.TextArea {
            id: cajaRespuesta
            Layout.fillWidth: true
            Layout.minimumHeight: Kirigami.Units.gridUnit * 5
            visible: raiz.promptCopiado || raiz.g.respuesta !== ""
            wrapMode: TextEdit.Wrap
            placeholderText: "Pegue aquí la respuesta de la IA (Ctrl+V)"
            text: raiz.g.respuesta
            onEditingFinished: raiz.g.fijarRespuesta(text)
            Keys.onPressed: event => { if ((event.modifiers & Qt.ControlModifier) && event.key === Qt.Key_V) Qt.callLater(() => raiz.g.fijarRespuesta(cajaRespuesta.text)) }
            Accessible.name: "La respuesta de la IA"
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: raiz.g.respuesta !== ""
            type: Kirigami.MessageType.Warning
            text: "Lo propuso la IA: cotéjelo con las páginas que cita. Se guarda con su sesión, marcado como de la IA."
            actions: [
                Kirigami.Action { text: "Descartar"; icon.name: "edit-delete"; onTriggered: raiz.g.descartarRespuesta() }
            ]
        }

        RowLayout {
            Layout.fillWidth: true
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font: Kirigami.Theme.smallFont
                text: "Lo que sigue: " + (raiz.g.tecnicaDatos.sigue || "")
            }
            QQC2.Button {
                visible: (raiz.g.tecnicaDatos.panel || "") !== ""
                text: "Ir"
                icon.name: "go-next"
                onClicked: raiz.g.seguir()
                Accessible.name: "Ir al paso que sigue"
            }
        }

        Kirigami.Heading { level: 4; text: "Sesiones de este libro"; visible: raiz.g.sesiones.length > 0 }
        Repeater {
            model: raiz.g.sesiones
            delegate: Kirigami.AbstractCard {
                id: tarjeta
                required property var modelData
                Layout.fillWidth: true
                contentItem: ColumnLayout {
                    spacing: 2
                    RowLayout {
                        QQC2.Label { text: tarjeta.modelData.titulo; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                        QQC2.ToolButton {
                            icon.name: "edit-delete"
                            onClicked: raiz.g.quitarSesion(tarjeta.modelData.id)
                            Accessible.name: "Quitar la sesión"
                            QQC2.ToolTip.text: "Quitar la sesión del diario"
                            QQC2.ToolTip.visible: hovered
                        }
                    }
                    QQC2.Label {
                        text: tarjeta.modelData.fecha + " · " + tarjeta.modelData.lugar + (tarjeta.modelData.ia ? " · con respuesta de la IA" : "")
                        opacity: 0.7
                        font: Kirigami.Theme.smallFont
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                    QQC2.Label {
                        visible: tarjeta.modelData.propio !== ""
                        text: tarjeta.modelData.propio
                        wrapMode: Text.Wrap
                        maximumLineCount: 4
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }
            }
        }
    }
}
