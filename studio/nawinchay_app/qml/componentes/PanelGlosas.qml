// PanelGlosas.qml — el margen: las glosas del libro de todos los lectores, en el orden del libro. Cada una dice su
// intención, dónde vive (aquí, KOReader, Zotero, Okular, Yachay) y su lugar; lo propio se corrige aquí (nota,
// intención, quitar); lo ajeno se hace propio con «Hacerla mía». El color del borde es el de su intención (un dato).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    spacing: 0

    // todas las glosas del libro o solo las de esta parte: un selector, con la cifra de cada una
    RowLayout {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.largeSpacing
        Layout.bottomMargin: Kirigami.Units.smallSpacing
        SelectorSegmentado {
            titulo: "Qué glosas"
            compacto: true
            opciones: [{ clave: "todas", texto: "Todas", contador: lector.totalGlosas, descripcion: "Las glosas del libro entero" },
                       { clave: "aqui", texto: lector.formato === "pdf" ? "Esta hoja" : "Este capítulo",
                         contador: lector.soloHoja ? lector.glosas.length : "",
                         descripcion: lector.formato === "pdf" ? "Solo las glosas de esta hoja" : "Solo las de este capítulo" }]
            actual: lector.soloHoja ? "aqui" : "todas"
            onElegida: (clave) => lector.fijarSoloHoja(clave === "aqui")
        }
        Item { Layout.fillWidth: true }
    }

    Item {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: lector.glosas.length === 0
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            icon.name: "draw-highlight"
            text: lector.soloHoja ? "Nada anotado en esta parte" : "Nada anotado todavía"
            explanation: "Seleccione un pasaje y elija su intención (Alt+1 a Alt+5)."
        }
    }

    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: lector.glosas.length > 0
        QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
        ListView {
            id: lista
            model: lector.glosas
            clip: true
            spacing: Kirigami.Units.smallSpacing
            bottomMargin: Kirigami.Units.largeSpacing
            leftMargin: Kirigami.Units.largeSpacing
            rightMargin: Kirigami.Units.largeSpacing
            delegate: QQC2.ItemDelegate {
                id: glosa
                required property var modelData
                readonly property bool activa: glosa.hovered || glosa.activeFocus || nota.activeFocus
                width: ListView.view.width - Kirigami.Units.largeSpacing * 2
                onClicked: lector.irAGlosa(modelData.clave)
                Accessible.name: modelData.intencionTexto + ": " + modelData.texto
                leftPadding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
                // la tarjeta, teñida del color de su intención (un dato de la anotación) y con su filo a la izquierda
                // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
                // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
                leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                topPadding: Kirigami.Units.smallSpacing * 2; bottomPadding: Kirigami.Units.smallSpacing * 2
                background: Rectangle {
                    radius: Kirigami.Units.cornerRadius
                    color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, glosa.modelData.color, glosa.pressed ? 0.20 : glosa.activa ? 0.13 : 0.07)
                    border.width: 1
                    border.color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, glosa.modelData.color, glosa.activa ? 0.45 : 0.22)
                    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                    Rectangle {
                        anchors.left: parent.left
                        anchors.leftMargin: Kirigami.Units.smallSpacing
                        anchors.verticalCenter: parent.verticalCenter
                        width: Kirigami.Units.smallSpacing * 0.75
                        height: parent.height - Kirigami.Units.smallSpacing * 2.5
                        radius: width / 2
                        color: glosa.modelData.color
                    }
                }
                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.smallSpacing / 2
                    // la intención, dónde vive y su lugar; al pasar, las acciones en la misma línea (sin saltos)
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                        spacing: Kirigami.Units.smallSpacing
                        QQC2.Label { text: glosa.modelData.intencionTexto; font.weight: Font.DemiBold }
                        QQC2.Label {
                            text: glosa.modelData.dondeVive + (glosa.modelData.pendiente ? " · sin volcar" : "")
                            opacity: 0.7
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                        QQC2.Label { text: glosa.modelData.lugar; opacity: 0.7; visible: !glosa.activa; font.features: { "tnum": 1 } }
                        QQC2.ToolButton {
                            visible: glosa.activa && glosa.modelData.propia
                            icon.name: "draw-highlight"
                            display: QQC2.AbstractButton.IconOnly
                            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                            Layout.preferredWidth: Layout.preferredHeight
                            padding: 0
                            onClicked: menuIntencion.popup()
                            Accessible.name: "Cambiar la intención"
                            QQC2.ToolTip.text: Accessible.name
                            QQC2.ToolTip.visible: hovered
                            QQC2.Menu {
                                id: menuIntencion
                                Repeater {
                                    model: lector.intenciones
                                    delegate: QQC2.MenuItem {
                                        required property var modelData
                                        text: modelData.texto
                                        checkable: true
                                        checked: glosa.modelData.intencion === modelData.clave
                                        onTriggered: lector.cambiarIntencion(glosa.modelData.clave, modelData.clave)
                                    }
                                }
                            }
                        }
                        QQC2.ToolButton {
                            visible: glosa.activa
                            icon.name: "document-new"
                            display: QQC2.AbstractButton.IconOnly
                            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                            Layout.preferredWidth: Layout.preferredHeight
                            padding: 0
                            onClicked: studio.fichador.preparar("textual", glosa.modelData.clave)
                            Accessible.name: "Fichar"
                            QQC2.ToolTip.text: "Fichar el pasaje"
                            QQC2.ToolTip.visible: hovered
                        }
                        QQC2.ToolButton {
                            visible: glosa.activa && !glosa.modelData.propia
                            icon.name: "list-add"
                            display: QQC2.AbstractButton.IconOnly
                            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                            Layout.preferredWidth: Layout.preferredHeight
                            padding: 0
                            onClicked: lector.hacerMia(glosa.modelData.clave)
                            Accessible.name: "Hacerla mía"
                            QQC2.ToolTip.text: "Hacerla mía: copiarla como glosa propia"
                            QQC2.ToolTip.visible: hovered
                        }
                        QQC2.ToolButton {
                            visible: glosa.activa && glosa.modelData.propia
                            icon.name: "edit-delete"
                            display: QQC2.AbstractButton.IconOnly
                            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                            Layout.preferredWidth: Layout.preferredHeight
                            padding: 0
                            onClicked: lector.quitar(glosa.modelData.clave)
                            Accessible.name: "Quitar la glosa"
                            QQC2.ToolTip.text: "Quitar la glosa"
                            QQC2.ToolTip.visible: hovered
                        }
                    }
                    QQC2.Label {
                        text: "«" + glosa.modelData.texto + "»"
                        font.italic: true
                        wrapMode: Text.Wrap
                        maximumLineCount: 4
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    // la nota propia: texto que se escribe en su lugar (sin la caja de un formulario hasta que tiene el foco)
                    QQC2.TextArea {
                        id: nota
                        visible: glosa.modelData.propia
                        text: glosa.modelData.nota
                        placeholderText: "Escribir una nota…"
                        wrapMode: TextEdit.Wrap
                        Layout.fillWidth: true
                        leftPadding: Kirigami.Units.smallSpacing
                        rightPadding: Kirigami.Units.smallSpacing
                        topPadding: Kirigami.Units.smallSpacing / 2
                        bottomPadding: Kirigami.Units.smallSpacing / 2
                        background: Rectangle {
                            radius: Kirigami.Units.cornerRadius
                            color: nota.activeFocus ? Kirigami.Theme.backgroundColor : "transparent"
                            border.width: nota.activeFocus ? 1 : 0
                            border.color: Kirigami.Theme.focusColor
                        }
                        onEditingFinished: if (text !== glosa.modelData.nota) lector.cambiarNota(glosa.modelData.clave, text)
                        Accessible.name: "Nota de la glosa"
                    }
                    QQC2.Label {
                        visible: glosa.modelData.fichaTexto !== ""
                        text: glosa.modelData.fichaTexto
                        color: glosa.modelData.fichaOk ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.neutralTextColor
                        font.pointSize: Kirigami.Theme.smallFont.pointSize
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                    QQC2.Label {
                        visible: !glosa.modelData.propia && glosa.modelData.nota !== ""
                        text: glosa.modelData.nota
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                }
            }
        }
    }
}
