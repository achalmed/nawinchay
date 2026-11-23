// VentanaCuaderno.qml — lo importado de un cuaderno de Gemini Notebook, para revisarlo con el libro al lado: cada pasaje que
// cita la IA con su lugar en el PDF (exacto, aproximado o no hallado) y la afirmación que respalda, con «Ir» (lo deja
// seleccionado en su hoja) y «Fichar» (la ficha de paráfrasis con el literal del PDF); las tarjetas, si eran tarjetas; y
// el texto completo. QML no escribe: todo va por `studio.cuaderno`.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.Popup {
    id: ventana
    objectName: "ventanaCuaderno"
    parent: QQC2.Overlay.overlay
    modal: true
    dim: true
    focus: true
    closePolicy: QQC2.Popup.CloseOnEscape
    width: Math.min(Kirigami.Units.gridUnit * 48, parent ? parent.width - Kirigami.Units.gridUnit * 2 : Kirigami.Units.gridUnit * 48)
    height: parent ? parent.height - Kirigami.Units.gridUnit * 3 : Kirigami.Units.gridUnit * 36
    x: parent ? Math.round((parent.width - width) / 2) : 0
    y: parent ? Math.round((parent.height - height) / 2) : 0
    padding: 0
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    background: Kirigami.ShadowedRectangle {
        color: Kirigami.Theme.backgroundColor
        radius: Kirigami.Units.cornerRadius * 2
        border.width: 1
        border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, ventana.oscuro ? 0.22 : 0.16)
        shadow.size: Kirigami.Units.gridUnit * 1.5
        shadow.yOffset: Kirigami.Units.smallSpacing
        shadow.color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, ventana.oscuro ? 4 : 2.5), ventana.oscuro ? 0.65 : 0.35)
    }
    QQC2.Overlay.modal: Rectangle { color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, 3), 0.4) }

    property var imp: ({})
    property string vista: "pasajes"
    function abrir(importacion) {
        imp = importacion || {}
        vista = (imp.tipo === "tarjetas") ? "tarjetas" : ((imp.pasajes || []).length ? "pasajes" : "texto")
        open()
    }

    contentItem: ColumnLayout {
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Kirigami.Heading { level: 3; text: ventana.imp.titulo || "Del cuaderno"; Layout.fillWidth: true; elide: Text.ElideRight }
                QQC2.Label {
                    text: (ventana.imp.tipoTexto || "") + " · " + (ventana.imp.fecha || "") + " · " + (ventana.imp.resumen || "")
                    font: Kirigami.Theme.smallFont
                    opacity: 0.7
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
            }
            SelectorSegmentado {
                visible: ventana.imp.tipo !== "tarjetas"
                opciones: [{ clave: "pasajes", texto: "Pasajes", icono: "view-list-details" }, { clave: "texto", texto: "Texto completo", icono: "text-x-generic" }]
                actual: ventana.vista
                onElegida: clave => ventana.vista = clave
            }
            BotonCierre { text: "Cerrar (Esc)"; onClicked: ventana.close() }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: ventana.vista === "texto" ? 1 : 0
            QQC2.ScrollView {
                id: desplazable
                contentWidth: availableWidth
                ColumnLayout {
                    width: desplazable.availableWidth - Kirigami.Units.largeSpacing * 4
                    x: Kirigami.Units.largeSpacing * 2
                    spacing: Kirigami.Units.largeSpacing
                    Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }
                    QQC2.Label {
                        Layout.fillWidth: true
                        visible: ventana.imp.tipo !== "tarjetas"
                        wrapMode: Text.Wrap
                        font: Kirigami.Theme.smallFont
                        opacity: 0.7
                        text: (ventana.imp.pasajes || []).length
                              ? "Cada pasaje se buscó en este PDF. Que esté no prueba la afirmación: léalo en su hoja antes de glosarlo o ficharlo."
                              : "La IA no copió pasajes entre «…»: no hay qué ubicar. Con «Para un cuaderno» el prompt se los pide."
                    }
                    Repeater {
                        model: ventana.imp.tipo === "tarjetas" ? [] : (ventana.imp.pasajes || [])
                        delegate: Kirigami.AbstractCard {
                            id: tarjeta
                            required property var modelData
                            Layout.fillWidth: true
                            readonly property bool hallado: tarjeta.modelData.estado !== "no_hallado"
                            contentItem: ColumnLayout {
                                spacing: Kirigami.Units.smallSpacing
                                QQC2.Label {
                                    visible: (tarjeta.modelData.contexto || "") !== ""
                                    text: tarjeta.modelData.contexto || ""
                                    font.bold: true
                                    wrapMode: Text.Wrap
                                    Layout.fillWidth: true
                                }
                                QQC2.Label {
                                    text: "«" + tarjeta.modelData.texto + "»"
                                    font.italic: true
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 6
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    Kirigami.Icon {
                                        source: tarjeta.hallado ? (tarjeta.modelData.estado === "exacto" && !tarjeta.modelData.discrepa ? "dialog-ok-apply" : "dialog-warning-symbolic") : "dialog-error-symbolic"
                                        implicitWidth: Kirigami.Units.iconSizes.small
                                        implicitHeight: implicitWidth
                                        isMask: true
                                        color: tarjeta.hallado ? (tarjeta.modelData.estado === "exacto" && !tarjeta.modelData.discrepa ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.neutralTextColor) : Kirigami.Theme.negativeTextColor
                                    }
                                    QQC2.Label {
                                        text: tarjeta.modelData.estadoTexto
                                        font: Kirigami.Theme.smallFont
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                    }
                                    QQC2.Button {
                                        visible: tarjeta.hallado
                                        text: "Ir"
                                        icon.name: "go-jump"
                                        onClicked: { studio.cuaderno.ir(ventana.imp.id, tarjeta.modelData.k); ventana.close() }
                                        QQC2.ToolTip.text: "Lo deja seleccionado en su hoja: para leerlo y glosarlo con la barra de siempre"
                                        QQC2.ToolTip.visible: hovered
                                    }
                                    QQC2.Button {
                                        visible: tarjeta.hallado
                                        text: "Fichar…"
                                        icon.name: "document-new"
                                        onClicked: { studio.cuaderno.fichar(ventana.imp.id, tarjeta.modelData.k); ventana.close() }
                                        QQC2.ToolTip.text: "Ficha de paráfrasis: el literal del PDF y la afirmación de la IA, marcada como de la IA"
                                        QQC2.ToolTip.visible: hovered
                                    }
                                }
                            }
                        }
                    }
                    Repeater {
                        model: ventana.imp.tipo === "tarjetas" ? (ventana.imp.tarjetas || []) : []
                        delegate: Kirigami.AbstractCard {
                            id: tarjetaEstudio
                            required property var modelData
                            property bool vuelta: false
                            Layout.fillWidth: true
                            contentItem: ColumnLayout {
                                spacing: Kirigami.Units.smallSpacing
                                QQC2.Label { text: tarjetaEstudio.modelData.frente; font.bold: true; wrapMode: Text.Wrap; Layout.fillWidth: true }
                                QQC2.Label {
                                    visible: tarjetaEstudio.vuelta
                                    text: tarjetaEstudio.modelData.dorso
                                    wrapMode: Text.Wrap
                                    Layout.fillWidth: true
                                }
                                QQC2.Button {
                                    text: tarjetaEstudio.vuelta ? "Ocultar" : "Mostrar la respuesta"
                                    icon.name: tarjetaEstudio.vuelta ? "view-hidden" : "view-visible"
                                    onClicked: tarjetaEstudio.vuelta = !tarjetaEstudio.vuelta
                                }
                            }
                        }
                    }
                    Item { Layout.preferredHeight: Kirigami.Units.largeSpacing }
                }
            }
            VistaTexto {
                markdown: true
                anchoLectura: Kirigami.Units.gridUnit * 40
                texto: ventana.imp.cuerpo || ""
                nombreAccesible: "Lo que devolvió el cuaderno"
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.largeSpacing
            QQC2.Label {
                Layout.fillWidth: true
                text: ventana.imp.tipo === "tarjetas"
                      ? "Tarjetas de la IA, para practicar aquí: no entran al repaso de sus fichas."
                      : "Lo propuso Gemini Notebook: queda en el diario como de la IA y por cotejar."
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
                elide: Text.ElideRight
            }
            BotonPrincipal { text: "Seguir leyendo"; icon.name: "dialog-ok-apply"; onClicked: ventana.close() }
        }
    }
}
