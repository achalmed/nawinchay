// DialogoPorque.qml — el porqué de una obra de una mesa de trabajo, escrito a mano (menú de la fila › Escribir el
// porqué…). Se abre con el porqué que la obra ya tiene, venga heredado de otro trabajo o escrito aquí; guardarlo
// vacío lo quita. Escribe `lib/mesas.py editar` por el controlador: aquí no se toca ningún archivo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: raiz
    readonly property var bib: studio.biblioteca
    property string clave: ""
    property string tituloObra: ""
    property string prestado: ""               // de qué trabajo venía, si venía prestado

    title: "El porqué de esta obra"
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 28
    standardButtons: Kirigami.Dialog.Ok | Kirigami.Dialog.Cancel
    showCloseButton: false                     // sin la × roja de la cabecera: Cancelar o Esc

    function abrir(fila) {
        raiz.clave = fila.clave || ""
        raiz.tituloObra = fila.titulo || ""
        raiz.prestado = fila.prestado || ""
        porque.text = fila.uso || ""
        open()
        porque.forceActiveFocus()
        porque.selectAll()
    }
    onAccepted: bib.escribirPorque(raiz.clave, porque.text.trim())

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        QQC2.Label {
            text: raiz.tituloObra
            font.weight: Font.DemiBold
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
        QQC2.Label {
            text: raiz.prestado !== "" ? "Ahora lleva el porqué de «" + raiz.prestado + "». Lo que escriba aquí es suyo y deja de ser prestado."
                                       : "Para qué está esta obra sobre la mesa: el artículo, el capítulo o el dato que le interesa."
            wrapMode: Text.Wrap
            opacity: 0.75
            Layout.fillWidth: true
        }
        QQC2.TextArea {
            id: porque
            placeholderText: "Arts. 13 a 17: derecho a la educación"
            wrapMode: TextEdit.Wrap
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 5
            Accessible.name: "El porqué de " + raiz.tituloObra
        }
        QQC2.Label {
            text: "Vacío, la obra se queda sin porqué."
            opacity: 0.65
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
    }
}
