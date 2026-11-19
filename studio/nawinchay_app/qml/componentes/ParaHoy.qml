// ParaHoy.qml — la columna «Para hoy» de la Biblioteca (maqueta aprobada): el repaso Leitner, lo que queda por fichar en
// el libro que se lee, las muestras C14.3 sin cotejar, la ficha de obra a medias y el libro que se lee sin clave para
// citar. Cada pendiente lleva a su lugar (abre el libro en el panel que toca); un mensaje solo informa.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var bib: studio.biblioteca
    spacing: Kirigami.Units.smallSpacing

    Kirigami.ListSectionHeader { Layout.fillWidth: true; text: "Para hoy" }
    QQC2.Label {
        visible: raiz.bib.leida && raiz.bib.paraHoy.length === 0
        text: "Nada pendiente: ni tarjetas, ni subrayados sin ficha, ni muestras por cotejar."
        wrapMode: Text.Wrap
        opacity: 0.7
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.largeSpacing
    }
    Repeater {
        model: raiz.bib.paraHoy
        delegate: Loader {
            required property var modelData
            required property int index
            Layout.fillWidth: true
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.rightMargin: Kirigami.Units.largeSpacing
            sourceComponent: modelData.tipo === "mensaje" ? mensaje : pendiente
            Component {
                id: pendiente
                QQC2.ItemDelegate {
                    onClicked: raiz.bib.accionHoy(index)
                    Accessible.name: modelData.titulo
                    contentItem: ColumnLayout {
                        spacing: 0
                        QQC2.Label { text: modelData.n; color: Kirigami.Theme.highlightColor; font.features: { "tnum": 1 } }
                        QQC2.Label { text: modelData.titulo; font.bold: true; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        QQC2.Label { text: modelData.detalle; visible: text !== ""; opacity: 0.7; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    }
                }
            }
            Component {
                id: mensaje
                Kirigami.InlineMessage {
                    visible: true
                    type: Kirigami.MessageType.Information
                    text: modelData.titulo
                }
            }
        }
    }
}
