// Biblioteca.qml — la portada: lo que se está leyendo en cualquier lector (según la base de lectura) y lo abierto aquí.
// Un clic abre el libro donde quedó. Sin libros todavía, una invitación a abrir el primero.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    readonly property var bib: studio.biblioteca
    contentWidth: availableWidth

    ColumnLayout {
        width: raiz.availableWidth
        spacing: Kirigami.Units.largeSpacing

        Kirigami.PlaceholderMessage {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit * 4
            visible: bib.enCurso.length === 0 && bib.recientes.length === 0
            icon.name: "bookcase"
            text: "Abra un PDF o un EPUB"
            explanation: "Lo que se anota aquí va a la base de lectura, junto con lo de KOReader, Zotero, Okular y Yachay. Los libros que lea en cualquiera de ellos aparecerán en esta portada."
            helpfulAction: Kirigami.Action {
                text: "Abrir…"
                icon.name: "document-open"
                onTriggered: studio.acciones.accion("archivo.abrir").disparar()
            }
        }

        Kirigami.Heading {
            level: 3
            text: "Leyendo ahora, en cualquier lector"
            visible: bib.enCurso.length > 0
            Layout.leftMargin: Kirigami.Units.largeSpacing * 2
            Layout.topMargin: Kirigami.Units.largeSpacing * 2
        }
        Repeater {
            model: bib.enCurso
            delegate: FilaLibro {
                required property var modelData
                Layout.fillWidth: true
                titulo: modelData.titulo
                detalle: modelData.detalle
                fraccion: modelData.fraccion
                icono: "x-office-document"
                onAbrir: bib.abrirDeCalibre(modelData.calibre_id)
            }
        }

        Kirigami.Heading {
            level: 3
            text: "Abiertos aquí"
            visible: bib.recientes.length > 0
            Layout.leftMargin: Kirigami.Units.largeSpacing * 2
            Layout.topMargin: Kirigami.Units.largeSpacing * 2
        }
        Repeater {
            model: bib.recientes
            delegate: FilaLibro {
                required property var modelData
                Layout.fillWidth: true
                titulo: modelData.titulo
                detalle: modelData.detalle
                fraccion: modelData.fraccion || 0
                activo: modelData.existe
                icono: modelData.icono
                onAbrir: bib.abrirReciente(modelData.ruta)
                onOlvidar: bib.olvidarReciente(modelData.ruta)
            }
        }
        Item { Layout.preferredHeight: Kirigami.Units.gridUnit }
    }
}
