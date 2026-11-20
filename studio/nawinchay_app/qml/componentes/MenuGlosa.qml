// MenuGlosa.qml — el menú de un resaltado, al hacer clic sobre él en la hoja (PDF) o en el capítulo (EPUB): su intención,
// dónde vive y su lugar arriba; cambiar la intención, la nota, fichar, la Guía (explicar, palabras, otra lengua), copiar,
// verlo en el margen, hacerlo suyo (si es de otro lector) o quitarlo (si es suyo). Al abrirse, la glosa queda seleccionada:
// la barra de anotar trabaja sobre ella. QML no escribe: todo va por `studio.lector`, `studio.fichador` y las acciones.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.Menu {
    id: raiz
    readonly property var lector: studio.lector
    property string clave: ""
    property var g: ({})

    function abrirPara(claveGlosa) {
        raiz.clave = claveGlosa
        raiz.g = lector.glosa(claveGlosa)
        if (!raiz.g || !raiz.g.clave) return
        lector.seleccionarGlosa(claveGlosa)
        raiz.popup()
    }

    // la cabecera: el color y el nombre de la intención, dónde vive y su lugar (no es una acción: no se ve apagada)
    QQC2.MenuItem {
        enabled: false
        contentItem: RowLayout {
            spacing: Kirigami.Units.smallSpacing
            Rectangle {
                implicitWidth: Kirigami.Units.smallSpacing * 2.5
                implicitHeight: implicitWidth
                radius: width / 2
                color: raiz.g.color || Kirigami.Theme.highlightColor
            }
            QQC2.Label { text: raiz.g.intencionTexto || "Resaltado"; font.weight: Font.DemiBold }
            QQC2.Label { text: [raiz.g.dondeVive, raiz.g.lugar].filter(x => x).join(" · "); opacity: 0.7; Layout.fillWidth: true }
        }
    }
    QQC2.MenuSeparator {}
    QQC2.Menu {
        id: menuIntencion
        title: raiz.g.propia ? "Intención" : "Intención (la hace suya)"
        Instantiator {
            model: raiz.lector.intenciones
            delegate: QQC2.MenuItem {
                required property var modelData
                text: modelData.texto + "  (" + modelData.atajo + ")"
                checkable: true
                checked: !!raiz.g.propia && raiz.g.intencion === modelData.clave
                onTriggered: {
                    if (!raiz.g.propia) raiz.lector.hacerMia(raiz.clave)
                    raiz.lector.cambiarIntencion(raiz.clave, modelData.clave)
                }
            }
            onObjectAdded: (i, o) => menuIntencion.insertItem(i, o)
            onObjectRemoved: (i, o) => menuIntencion.removeItem(o)
        }
    }
    QQC2.MenuItem {
        text: raiz.g.nota ? "Cambiar la nota…" : "Escribir una nota…"
        icon.name: "document-edit"
        onTriggered: nota.abrir()
    }
    QQC2.MenuItem {
        text: "Fichar…"
        icon.name: "document-new"
        onTriggered: studio.fichador.preparar("textual", raiz.clave)
    }
    QQC2.Menu {
        title: "Guía"
        icon.name: "help-hint"
        QQC2.MenuItem { text: "Explicar el pasaje"; onTriggered: studio.acciones.accion("guia.explicar").disparar() }
        QQC2.MenuItem { text: "Palabras desconocidas"; onTriggered: studio.acciones.accion("guia.vocabulario").disparar() }
        QQC2.MenuItem { text: "Leer en inglés u otra lengua"; onTriggered: studio.acciones.accion("guia.otra_lengua").disparar() }
        QQC2.MenuItem { text: "Este párrafo"; onTriggered: studio.acciones.accion("guia.parrafo").disparar() }
    }
    QQC2.MenuItem {
        text: "Copiar con su página"
        icon.name: "edit-copy"
        onTriggered: studio.acciones.accion("anotar.copiar").disparar()
    }
    QQC2.MenuItem {
        text: "Verla en el margen"
        icon.name: "view-list-text"
        onTriggered: { studio.espacio.fijarPanel("glosas"); studio.espacio.pedir("panel", {}); raiz.lector.irAGlosa(raiz.clave) }
    }
    QQC2.MenuSeparator {}
    QQC2.MenuItem {
        visible: !raiz.g.propia
        height: visible ? implicitHeight : 0
        text: "Hacerla mía"
        icon.name: "list-add"
        onTriggered: raiz.lector.hacerMia(raiz.clave)
    }
    QQC2.MenuItem {
        visible: !!raiz.g.propia
        height: visible ? implicitHeight : 0
        text: "Quitar el resaltado"
        icon.name: "edit-delete"
        onTriggered: { raiz.lector.limpiarSeleccion(); raiz.lector.quitar(raiz.clave) }
    }

    Kirigami.PromptDialog {
        id: nota
        parent: QQC2.Overlay.overlay
        title: "Nota de la glosa"
        standardButtons: Kirigami.Dialog.Save | Kirigami.Dialog.Cancel
        function abrir() { campo.text = raiz.g.nota || ""; open(); campo.forceActiveFocus() }
        onAccepted: {
            if (!raiz.g.propia) raiz.lector.hacerMia(raiz.clave)
            raiz.lector.cambiarNota(raiz.clave, campo.text)
        }
        QQC2.TextArea {
            id: campo
            implicitWidth: Kirigami.Units.gridUnit * 24
            implicitHeight: Kirigami.Units.gridUnit * 6
            wrapMode: TextEdit.Wrap
            placeholderText: "Con sus palabras: qué dice, para qué le sirve, qué le falta"
            Accessible.name: "Nota de la glosa"
        }
    }
}
