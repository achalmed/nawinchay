// BarraAnotar.qml — aparece con una selección y flota sobre el libro. Tres grupos:
//   1. «Anotar como»: las cinco intenciones (cita, paráfrasis, dato, concepto, duda) como chips con su color, en un
//      pozo propio; la elegida (la de Ctrl+H) va rellena y con borde, las demás se tiñen al pasar el ratón.
//   2. Lo que se hace con el pasaje: «Nota…», «Fichar…», «Definir» (hasta tres palabras), «Copiar» y «Guía».
//   3. Soltar la selección, discreto, al final.
// El color de cada intención es un dato que llega de Python; lo demás sale del tema. Los atajos, en la ayuda
// emergente. Si el ancho no alcanza, las acciones quedan solo con su icono; si tampoco, las intenciones van arriba.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.Pane {
    id: raiz
    readonly property var lector: studio.lector
    // el ancho del que dispone la barra (lo fija quien la pone)
    property real disponible: Kirigami.Units.gridUnit * 60
    // dos filas (las intenciones arriba, las acciones abajo) y chips más ceñidos: el celular
    readonly property bool dosFilas: disponible < Kirigami.Units.gridUnit * 36
    // las acciones solo con su icono cuando su texto no cabe (estimado sin depender de sí mismo: sin bucles)
    readonly property bool compacta: dosFilas || disponible < anchoConTextos
    readonly property real anchoConTextos: {
        const textos = ["Nota…", "Fichar…", "Copiar", "Guía"].concat(botonDefinir.visible ? ["Definir"] : [])
        const porBoton = Kirigami.Units.iconSizes.smallMedium + Kirigami.Units.smallSpacing * 6
        let ancho = pozo.implicitWidth + fila.columnSpacing + cerrar.implicitWidth + Kirigami.Units.smallSpacing * 4
                    + leftPadding + rightPadding
        for (const t of textos) ancho += porBoton + medida.advanceWidth(t)
        return ancho
    }
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark

    // el atajo de una acción con lo que va delante («Ctrl+H» → «: también con Ctrl+H»), o nada si no tiene
    function atajoDe(nombre, prefijo) {
        const a = studio.acciones.accion(nombre)
        return a && a.atajoTexto ? prefijo + a.atajoTexto : ""
    }
    function conAtajo(texto, nombre) { return texto + atajoDe(nombre, " · ") }

    padding: Kirigami.Units.smallSpacing + Kirigami.Units.smallSpacing / 2
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false

    FontMetrics { id: medida; font: Kirigami.Theme.defaultFont }

    background: Kirigami.ShadowedRectangle {
        color: Kirigami.Theme.backgroundColor
        radius: Kirigami.Units.cornerRadius * 2
        border.width: 1
        border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.22 : 0.16)
        shadow.size: Kirigami.Units.gridUnit
        shadow.yOffset: Kirigami.Units.smallSpacing / 2
        shadow.color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, raiz.oscuro ? 4 : 2.5), raiz.oscuro ? 0.6 : 0.3)
    }

    contentItem: GridLayout {
        id: fila
        columns: raiz.dosFilas ? 1 : 2
        columnSpacing: Kirigami.Units.smallSpacing * 2
        rowSpacing: Kirigami.Units.smallSpacing

        // ------------------------------------------------------------------------- 1. anotar como (las intenciones)
        Rectangle {
            id: pozo
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            implicitWidth: chips.implicitWidth + Kirigami.Units.smallSpacing
            implicitHeight: chips.implicitHeight + Kirigami.Units.smallSpacing
            radius: height / 2
            color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.07 : 0.05)
            border.width: 1
            border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.12 : 0.10)
            Accessible.role: Accessible.Grouping
            Accessible.name: "Anotar como"

            Row {
                id: chips
                anchors.centerIn: parent
                spacing: Kirigami.Units.smallSpacing / 2
                Repeater {
                    model: raiz.lector.intenciones
                    delegate: QQC2.AbstractButton {
                        id: chip
                        required property var modelData
                        readonly property bool elegida: raiz.lector.intencion === modelData.clave
                        readonly property real holgura: raiz.dosFilas ? Kirigami.Units.smallSpacing : Kirigami.Units.smallSpacing * 2
                        text: modelData.texto
                        hoverEnabled: true
                        focusPolicy: Qt.TabFocus
                        onClicked: raiz.lector.anotar(modelData.clave)
                        Accessible.name: "Anotar como " + modelData.texto + (elegida ? ", la intención elegida" : "")
                        QQC2.ToolTip.text: "Anotar como " + modelData.texto.toLowerCase() + " · " + modelData.atajo
                                           + (elegida ? "\nEs la intención elegida" + raiz.atajoDe("anotar.resaltar", ": también con ") : "")
                        QQC2.ToolTip.visible: hovered || visualFocus
                        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

                        leftPadding: holgura
                        rightPadding: holgura + Kirigami.Units.smallSpacing / 2
                        topPadding: Kirigami.Units.smallSpacing
                        bottomPadding: Kirigami.Units.smallSpacing
                        implicitWidth: implicitContentWidth + leftPadding + rightPadding
                        implicitHeight: Math.max(Kirigami.Units.gridUnit * 1.5, implicitContentHeight + topPadding + bottomPadding)

                        background: Rectangle {
                            radius: height / 2
                            color: chip.pressed ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, chip.modelData.color, 0.42)
                                 : chip.elegida ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, chip.modelData.color, chip.hovered ? 0.36 : 0.28)
                                 : chip.hovered ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, chip.modelData.color, 0.16)
                                 : "transparent"
                            // el foco por teclado, un borde doble del color de la intención: el color de foco del tema
                            // (rojo en Lliphi) se confundiría con la Duda
                            border.width: chip.visualFocus ? 2 : 1
                            border.color: chip.visualFocus ? chip.modelData.color
                                        : chip.elegida ? chip.modelData.color
                                        : chip.hovered ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, chip.modelData.color, 0.55)
                                        : "transparent"
                            Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                        }
                        contentItem: RowLayout {
                            spacing: Kirigami.Units.smallSpacing + Kirigami.Units.smallSpacing / 2
                            Rectangle {          // el color de la intención: un dato de la anotación, no de la ventana
                                Layout.alignment: Qt.AlignVCenter
                                implicitWidth: Kirigami.Units.smallSpacing * 2.5
                                implicitHeight: implicitWidth
                                radius: width / 2
                                color: chip.modelData.color
                                border.width: 1
                                border.color: Kirigami.ColorUtils.linearInterpolation(chip.modelData.color, Kirigami.Theme.textColor, 0.3)
                            }
                            QQC2.Label {
                                text: chip.text
                                font.weight: chip.elegida ? Font.DemiBold : Font.Normal
                            }
                        }
                    }
                }
            }
        }

        // ------------------------------------------------------------- 2. qué hacer con el pasaje · 3. soltarlo
        RowLayout {
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            spacing: 0
            QQC2.ToolButton {
                text: "Nota…"
                icon.name: "document-edit"
                display: raiz.compacta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                onClicked: studio.acciones.accion("anotar.nota").disparar()
                QQC2.ToolTip.text: raiz.conAtajo("Anotar con una nota propia", "anotar.nota")
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            QQC2.ToolButton {
                text: "Fichar…"
                icon.name: "document-new"
                display: raiz.compacta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                onClicked: studio.acciones.accion("anotar.fichar").disparar()
                QQC2.ToolTip.text: raiz.conAtajo("Fichar el pasaje con su página impresa", "anotar.fichar")
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            QQC2.ToolButton {
                id: botonDefinir
                text: "Definir"
                icon.name: "accessories-dictionary"
                display: raiz.compacta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                visible: raiz.lector.seleccionTexto.split(" ").length <= 3
                onClicked: studio.acciones.accion("anotar.definir").disparar()
                QQC2.ToolTip.text: raiz.conAtajo("Definir la palabra", "anotar.definir")
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            QQC2.ToolButton {
                text: "Copiar"
                icon.name: "edit-copy"
                display: raiz.compacta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                onClicked: studio.acciones.accion("anotar.copiar").disparar()
                QQC2.ToolTip.text: raiz.conAtajo("Copiar el pasaje con su página", "anotar.copiar")
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            QQC2.ToolButton {
                id: botonGuia
                text: "Guía"
                icon.name: "help-hint"
                display: raiz.compacta ? QQC2.AbstractButton.IconOnly : QQC2.AbstractButton.TextBesideIcon
                down: menuGuia.visible
                onClicked: menuGuia.open()
                QQC2.ToolTip.text: "Copiar el prompt de una técnica sobre este pasaje"
                QQC2.ToolTip.visible: hovered && !menuGuia.visible
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                QQC2.Menu {
                    id: menuGuia
                    y: -height                  // hacia arriba: la barra flota al pie de la hoja
                    QQC2.MenuItem { text: raiz.conAtajo("Explicar el pasaje (después de intentarlo)", "guia.explicar"); icon.name: "help-hint"; onTriggered: studio.acciones.accion("guia.explicar").disparar() }
                    QQC2.MenuItem { text: "Palabras desconocidas"; icon.name: "accessories-dictionary"; onTriggered: studio.acciones.accion("guia.vocabulario").disparar() }
                    QQC2.MenuItem { text: "Leer en inglés u otra lengua"; icon.name: "preferences-desktop-locale"; onTriggered: studio.acciones.accion("guia.otra_lengua").disparar() }
                    QQC2.MenuItem { text: "Este párrafo: predecir, preguntar, aclarar"; icon.name: "view-list-text"; onTriggered: studio.acciones.accion("guia.parrafo").disparar() }
                }
            }

            Kirigami.Separator {
                Layout.fillHeight: true
                Layout.topMargin: Kirigami.Units.smallSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                Layout.leftMargin: Kirigami.Units.smallSpacing
                Layout.rightMargin: Kirigami.Units.smallSpacing
            }
            QQC2.ToolButton {
                id: cerrar
                onClicked: raiz.lector.limpiarSeleccion()
                Accessible.name: "Soltar la selección"
                QQC2.ToolTip.text: "Soltar la selección"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                // una X monocroma: el «window-close» de muchos temas es un círculo rojo que compite con la Duda
                contentItem: Kirigami.Icon {
                    source: "close-symbolic"
                    fallback: "window-close-symbolic"
                    implicitWidth: Kirigami.Units.iconSizes.small
                    implicitHeight: Kirigami.Units.iconSizes.small
                    color: Kirigami.Theme.textColor
                    opacity: cerrar.hovered || cerrar.visualFocus ? 1 : 0.75
                }
            }
        }
    }
}
