// DialogoDefinicion.qml — «Definir» (Ctrl+Alt+D): la palabra en los diccionarios StarDict de KOReader; sin ellos, el DLE
// de la RAE y Wikipedia en el navegador.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: raiz
    readonly property var d: studio.definidor
    readonly property var r: d.resultado
    title: "Definir: " + (r.palabra || "")
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    standardButtons: Kirigami.Dialog.NoButton
    showCloseButton: false              // sin la × roja de la cabecera ni el «Cerrar» con su icono rojo: Esc o «Listo»
    customFooterActions: [ Kirigami.Action { text: "Listo"; onTriggered: raiz.close() } ]
    Connections { target: studio.definidor; function onPedirDialogo() { raiz.open() } }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        Repeater {
            model: raiz.r.resultados || []
            delegate: ColumnLayout {
                required property var modelData
                Layout.fillWidth: true
                QQC2.Label { text: modelData.palabra + " · " + modelData.diccionario; font.bold: true }
                QQC2.Label { text: modelData.definicion; wrapMode: Text.Wrap; Layout.fillWidth: true; textFormat: Text.PlainText }
            }
        }
        Kirigami.Icon {
            visible: (raiz.r.resultados || []).length === 0
            Layout.alignment: Qt.AlignHCenter
            source: "accessories-dictionary"
            implicitWidth: Kirigami.Units.iconSizes.large
            implicitHeight: implicitWidth
            opacity: 0.6
        }
        QQC2.Label {
            visible: (raiz.r.resultados || []).length === 0
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            text: raiz.r.hayDiccionarios ? "No está en los diccionarios instalados."
                  : "No hay diccionarios instalados. Copie diccionarios StarDict en la carpeta de KOReader (~/.config/koreader/data/dict) y servirán aquí y allá."
        }
        Flow {
            Layout.alignment: Qt.AlignHCenter
            spacing: Kirigami.Units.smallSpacing
            Repeater {
                model: raiz.r.web || []
                delegate: QQC2.Button {
                    required property var modelData
                    text: "Buscar en " + modelData.nombre
                    icon.name: "internet-web-browser"
                    onClicked: raiz.d.abrirWeb(modelData.url)
                }
            }
        }
    }
}
