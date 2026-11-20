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
    spacing: Kirigami.Units.smallSpacing * 2

    Kirigami.Heading { level: 3; text: "Para hoy"; Layout.fillWidth: true; Layout.margins: Kirigami.Units.largeSpacing; Layout.bottomMargin: 0 }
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
                // una tarjeta: la cifra grande, qué es y su detalle; la flecha dice que lleva a su lugar
                QQC2.ItemDelegate {
                    id: tarjeta
                    onClicked: raiz.bib.accionHoy(index)
                    Accessible.name: modelData.n + ": " + modelData.titulo
                    hoverEnabled: true
                    padding: Kirigami.Units.largeSpacing
                    // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
                    // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
                    leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                    topPadding: Kirigami.Units.smallSpacing * 2; bottomPadding: Kirigami.Units.smallSpacing * 2
                    background: Rectangle {
                        radius: Kirigami.Units.cornerRadius * 2
                        color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor,
                                                                      tarjeta.pressed ? 0.12 : tarjeta.hovered ? 0.08 : 0.04)
                        border.width: 1
                        border.color: tarjeta.visualFocus ? Kirigami.Theme.focusColor
                                    : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, tarjeta.hovered ? 0.2 : 0.11)
                        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                    }
                    contentItem: RowLayout {
                        spacing: Kirigami.Units.largeSpacing
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: Kirigami.Units.smallSpacing / 2
                            QQC2.Label { text: modelData.n; font.weight: Font.DemiBold; font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.25; font.features: { "tnum": 1 } }
                            QQC2.Label { text: modelData.titulo; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            QQC2.Label { text: modelData.detalle; visible: text !== ""; opacity: 0.7; font.pointSize: Kirigami.Theme.smallFont.pointSize; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        }
                        Kirigami.Icon {
                            source: "go-next-symbolic"
                            fallback: "go-next"
                            isMask: true
                            color: Kirigami.Theme.textColor
                            opacity: tarjeta.hovered ? 0.9 : 0.4
                            implicitWidth: Kirigami.Units.iconSizes.small
                            implicitHeight: implicitWidth
                            Layout.alignment: Qt.AlignVCenter
                        }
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
