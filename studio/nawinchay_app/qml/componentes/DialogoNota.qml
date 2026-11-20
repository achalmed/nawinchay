// DialogoNota.qml — anotar la selección con una nota propia y su intención (Ctrl+Alt+N).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: raiz
    readonly property var lector: studio.lector
    title: "Anotar con nota"
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    showCloseButton: false              // sin la × roja de la cabecera: Cancelar o Esc

    function abrir() {
        if (!lector.haySeleccion) return
        nota.text = ""
        intencion.currentIndex = 0
        open()
        nota.forceActiveFocus()
    }
    onAccepted: lector.anotarConNota(intencion.currentValue, nota.text)

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        QQC2.Label {
            text: "«" + lector.seleccionTexto + "»"
            font.italic: true
            wrapMode: Text.Wrap
            maximumLineCount: 5
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
        QQC2.ComboBox {
            id: intencion
            model: lector.intenciones
            textRole: "texto"
            valueRole: "clave"
            Accessible.name: "Intención"
        }
        QQC2.TextArea {
            id: nota
            placeholderText: "Lo que piensa de este pasaje"
            wrapMode: TextEdit.Wrap
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 6
            Accessible.name: "Nota"
        }
    }
}
