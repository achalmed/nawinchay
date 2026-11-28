// AjustesVoz.qml — lo que se elige de la voz que lee en alto (decisiones §2.14): la voz del motor, la velocidad y si al
// acabar el capítulo sigue en el siguiente. Va en un flotante como «Aa» porque el motor ofrece más de cien voces y eso
// no cabe en la barra. Sin motor instalado, en vez de los controles se explica qué falta (lo dice Python en `motivo`).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.Popup {
    id: raiz
    readonly property var voz: studio.voz
    padding: Kirigami.Units.largeSpacing
    width: Kirigami.Units.gridUnit * 22
    background: BarraFlotante {}

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        // sin el plugin del motor no hay nada que ajustar: se dice qué instalar y se acaba
        QQC2.Label {
            visible: !raiz.voz.disponible
            Layout.fillWidth: true
            text: raiz.voz.motivo
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
        }

        Kirigami.FormLayout {
            visible: raiz.voz.disponible
            Layout.fillWidth: true

            QQC2.ComboBox {
                Kirigami.FormData.label: "Voz:"
                Layout.fillWidth: true
                model: raiz.voz.voces
                textRole: "texto"
                valueRole: "nombre"
                currentIndex: { for (let i = 0; i < raiz.voz.voces.length; ++i) if (raiz.voz.voces[i].nombre === raiz.voz.voz) return i; return 0 }
                onActivated: raiz.voz.fijarVoz(currentValue)
                QQC2.ToolTip.text: "Las voces en español del motor del sistema"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                Accessible.name: "Voz que lee"
            }
            RowLayout {
                Kirigami.FormData.label: "Velocidad:"
                QQC2.Slider {
                    id: vel
                    Layout.fillWidth: true
                    from: -1
                    to: 1
                    stepSize: 0.1
                    value: raiz.voz.velocidad
                    onMoved: raiz.voz.fijarVelocidad(value)
                    Accessible.name: "Velocidad de la voz"
                }
                QQC2.Label {
                    text: raiz.voz.velocidades.reduce((mejor, v) =>
                        Math.abs(v.valor - raiz.voz.velocidad) < Math.abs(mejor.valor - raiz.voz.velocidad) ? v : mejor,
                        raiz.voz.velocidades[0]).texto
                    opacity: 0.7
                    Layout.minimumWidth: Kirigami.Units.gridUnit * 5
                }
            }
            QQC2.CheckBox {
                Kirigami.FormData.label: "Capítulos:"
                text: "Seguir en el siguiente"
                checked: raiz.voz.seguirCapitulos
                onToggled: raiz.voz.fijarSeguirCapitulos(checked)
            }
        }
    }
}
