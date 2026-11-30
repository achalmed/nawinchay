// PanelObra.qml — la ficha de obra (C3.1): las seis preguntas con palabras propias (cada una dice si es propia, corta o
// copiada del libro), temas y signo. Es la de Yachay (la trae la base de lectura); lo escrito aquí es borrador hasta
// «Llevar a Yachay», que simula antes y no pisa una versión más nueva.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    readonly property var e: studio.estudio
    contentWidth: availableWidth
    implicitWidth: 0            // el panel no pide ancho: se lo da el margen (ver `Perezoso` en PanelLateral.qml)

    ColumnLayout {
        // los márgenes del margen: el contenido no toca las pestañas ni el borde de la ventana
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

        Repeater {
            model: raiz.e.obra
            delegate: ColumnLayout {
                id: campo
                required property var modelData
                Layout.fillWidth: true
                spacing: 2
                RowLayout {
                    QQC2.Label { text: campo.modelData.titulo; font.weight: Font.DemiBold; Layout.fillWidth: true }
                    // si lo escrito es propio, corto o copiado del libro: una etiqueta del color de su nivel
                    EtiquetaNivel {
                        text: ({ "propia": "palabras propias", "corta": "corta", "copiada": "copiada del libro", "vacía": "vacía", "comprobando": "comprobando…" })[campo.modelData.estado] || ""
                        nivel: ({ "propia": "positivo", "copiada": "negativo", "corta": "neutro" })[campo.modelData.estado] || ""
                        icono: ({ "propia": "dialog-ok", "copiada": "dialog-warning" })[campo.modelData.estado] || ""
                    }
                }
                QQC2.TextArea {
                    Layout.fillWidth: true
                    placeholderText: campo.modelData.guia
                    wrapMode: TextEdit.Wrap
                    text: campo.modelData.texto
                    onEditingFinished: raiz.e.fijarObra(campo.modelData.clave, text)
                    Accessible.name: campo.modelData.titulo
                }
                QQC2.Label {
                    visible: campo.modelData.pasaje !== ""
                    text: "Repite del libro: «" + campo.modelData.pasaje + "»"
                    color: Kirigami.Theme.negativeTextColor
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                    font: Kirigami.Theme.smallFont
                }
            }
        }
        QQC2.Label { text: "Temas"; font.weight: Font.DemiBold; Layout.topMargin: Kirigami.Units.smallSpacing }
        QQC2.TextField {
            Layout.fillWidth: true
            placeholderText: "Temas o variables, separados por comas"
            text: raiz.e.temas
            onEditingFinished: raiz.e.fijarObra("temas", text)
            Accessible.name: "Temas o variables"
        }
        RowLayout {
            Layout.topMargin: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.largeSpacing
            QQC2.Label { text: "Signo"; font.weight: Font.DemiBold }
            QQC2.ComboBox {
                model: raiz.e.signos
                displayText: currentText === "" ? "sin signo" : currentText
                currentIndex: raiz.e.signos.indexOf(raiz.e.signo)
                onActivated: raiz.e.fijarObra("signo", currentText)
                Accessible.name: "Signo del hallazgo"
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            text: raiz.e.estadoObra
            wrapMode: Text.Wrap
            opacity: 0.8
        }
        // Simular y «Dar por leída» a la izquierda; lo principal (llevarla a Yachay) a la derecha, con el relleno del acento
        Flow {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.smallSpacing
            QQC2.Button { text: "Simular"; icon.name: "system-run"; flat: true; onClicked: raiz.e.simularObra() }
            QQC2.Button { text: "Dar por leída"; icon.name: "dialog-ok"; flat: true; visible: !raiz.e.conflictoObra; onClicked: raiz.e.llevarObra(true) }
            BotonPrincipal { text: "Llevar a Yachay"; icon.name: "document-send"; visible: !raiz.e.conflictoObra; onClicked: raiz.e.llevarObra(false) }
            QQC2.Button { text: "Quedarme con la de Yachay"; visible: raiz.e.conflictoObra; onClicked: raiz.e.quedarseConYachay() }
            BotonPrincipal { text: "Llevar la mía sobre la suya"; visible: raiz.e.conflictoObra; onClicked: raiz.e.llevarSobreYachay() }
        }
    }
}
