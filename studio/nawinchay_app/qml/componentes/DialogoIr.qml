// DialogoIr.qml — ir a una hoja del PDF o a un capítulo del EPUB por su número (Ctrl+G).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: raiz
    readonly property var lector: studio.lector
    title: lector.formato === "pdf" ? "Ir a la hoja" : "Ir al capítulo"
    padding: Kirigami.Units.largeSpacing
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    showCloseButton: false              // sin la × roja de la cabecera: Cancelar o Esc
    onOpened: { numero.value = lector.formato === "pdf" ? lector.hoja : lector.capitulo; numero.forceActiveFocus() }
    onAccepted: lector.irACapitulo(numero.value)

    RowLayout {
        QQC2.SpinBox {
            id: numero
            from: 1
            to: Math.max(1, lector.formato === "pdf" ? lector.hojas : lector.capitulos)
            editable: true
            Accessible.name: raiz.title
        }
        QQC2.Label { text: "de " + numero.to }
    }
}
