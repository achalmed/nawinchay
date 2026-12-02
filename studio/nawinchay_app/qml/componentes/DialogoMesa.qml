// DialogoMesa.qml — una mesa de trabajo nueva: su nombre y su tipo (Archivo › Nueva mesa de trabajo…). Con una fila,
// la mesa nace con esa obra dentro; sin ella, nace vacía y se le añaden obras desde el menú de cada fila. Quien escribe
// es `lib/mesas.py` de biblioteca-studio, por el controlador: aquí no se arma ningún archivo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: raiz
    readonly property var bib: studio.biblioteca
    property string clave: ""                  // la fila con que nace la mesa, si se pidió desde su menú
    property string tituloObra: ""

    title: "Nueva mesa de trabajo"
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 26
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    showCloseButton: false                     // sin la × roja de la cabecera: Cancelar o Esc

    function abrir(claveFila, titulo) {
        raiz.clave = claveFila || ""
        raiz.tituloObra = titulo || ""
        nombre.text = ""
        tipo.currentIndex = Math.max(0, bib.tiposDeMesa.findIndex(t => t.clave === "lectura"))
        open()
        nombre.forceActiveFocus()
    }
    onAccepted: bib.crearMesaCon(nombre.text, tipo.currentValue, raiz.clave)

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        QQC2.Label {
            text: raiz.tituloObra !== "" ? "Nace con «" + raiz.tituloObra + "» dentro."
                                         : "Nace vacía: añádale obras desde el menú de cada libro."
            wrapMode: Text.Wrap
            opacity: 0.75
            Layout.fillWidth: true
        }
        QQC2.TextField {
            id: nombre
            placeholderText: "Cómo la llama (Marco legal, Normas del PL 12251…)"
            Layout.fillWidth: true
            Accessible.name: "Nombre de la mesa"
            onAccepted: if (text.trim() !== "") raiz.accept()
        }
        RowLayout {
            spacing: Kirigami.Units.smallSpacing
            QQC2.Label { text: "Tipo:" }
            QQC2.ComboBox {
                id: tipo
                model: raiz.bib.tiposDeMesa
                textRole: "texto"
                valueRole: "clave"
                Layout.fillWidth: true
                Accessible.name: "Tipo de la mesa"
            }
        }
        QQC2.Label {
            text: "El tipo la agrupa en la columna de la izquierda."
            opacity: 0.65
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
    }
}
