// PanelPasadas.qml — las tres pasadas (C3.4): cada una con su cronómetro (uno a la vez, tope de 240 min por tramo),
// «Terminar», «Corregir el tiempo» y la nota «Lo que saqué de esta pasada».
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    implicitWidth: 0            // el panel no pide ancho: se lo da el margen (ver `Perezoso` en PanelLateral.qml)
    readonly property var e: studio.estudio
    contentWidth: availableWidth

    ColumnLayout {
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing
        Item { Layout.preferredHeight: 0 }

        Repeater {
            model: raiz.e.pasadas
            delegate: Kirigami.AbstractCard {
                id: tarjeta
                required property var modelData
                Layout.fillWidth: true
                highlighted: modelData.enCurso
                contentItem: ColumnLayout {
                    spacing: Kirigami.Units.smallSpacing
                    RowLayout {
                        Kirigami.Heading { level: 4; text: tarjeta.modelData.titulo; Layout.fillWidth: true }
                        QQC2.Label {
                            text: { raiz.e.textoCurso; return raiz.e.tiempo(tarjeta.modelData.n) }
                            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.3
                            font.weight: tarjeta.modelData.enCurso ? Font.DemiBold : Font.Normal
                            color: tarjeta.modelData.enCurso ? Kirigami.Theme.highlightColor : Kirigami.Theme.textColor
                            font.features: { "tnum": 1 }
                        }
                    }
                    QQC2.Label {
                        text: tarjeta.modelData.guia + (tarjeta.modelData.terminada ? " · terminada" : "")
                              + (tarjeta.modelData.corregida ? " · tiempo corregido" : "")
                        opacity: 0.7
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                        font: Kirigami.Theme.smallFont
                    }
                    QQC2.TextArea {
                        Layout.fillWidth: true
                        placeholderText: "Lo que saqué de esta pasada"
                        wrapMode: TextEdit.Wrap
                        text: tarjeta.modelData.nota
                        onEditingFinished: raiz.e.fijarNota(tarjeta.modelData.n, text)
                        Accessible.name: "Lo que saqué de la pasada " + tarjeta.modelData.n
                    }
                    Flow {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing
                        BotonPrincipal {
                            text: tarjeta.modelData.enCurso ? "Pausar" : "Empezar"
                            icon.name: tarjeta.modelData.enCurso ? "media-playback-pause" : "media-playback-start"
                            onClicked: tarjeta.modelData.enCurso ? raiz.e.pausar() : raiz.e.empezar(tarjeta.modelData.n)
                        }
                        QQC2.Button {
                            text: "Terminar"
                            flat: true
                            icon.name: "dialog-ok"
                            enabled: !tarjeta.modelData.terminada
                            onClicked: raiz.e.terminar(tarjeta.modelData.n)
                        }
                        QQC2.Button {
                            flat: true
                            text: "Corregir el tiempo"
                            icon.name: "chronometer-reset"
                            onClicked: { corregir.n = tarjeta.modelData.n; corregir.open() }
                        }
                    }
                }
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            wrapMode: Text.Wrap
            opacity: 0.7
            font: Kirigami.Theme.smallFont
            text: "Un cronómetro a la vez; cerrar el libro lo pausa. Las pasadas quedan en el diario del libro."
        }
    }

    Kirigami.PromptDialog {
        id: corregir
        property int n: 1
        title: "Corregir el tiempo de la pasada " + n
        standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
        onAccepted: raiz.e.corregir(n, minutos.value)
        RowLayout {
            QQC2.SpinBox { id: minutos; from: 0; to: 600; editable: true; Accessible.name: "Minutos" }
            QQC2.Label { text: "minutos en total" }
        }
    }
}
