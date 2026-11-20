// DialogoFichar.qml — «Fichar…» (Ctrl+Alt+F): una ficha textual o de paráfrasis del pasaje, con su página impresa, en el
// escrito que se elija. Primero «Simular» (qué archivo y el cotejo con la página), después «Guardar la ficha». La cita
// para LaTeX Studio y la ayuda de la IA (copiar el prompt, pegar lo que devolvió: queda marcada como de la IA).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

Kirigami.Dialog {
    id: raiz
    readonly property var f: studio.fichador
    readonly property var d: f.datos
    readonly property var s: f.simulacion
    readonly property bool parafrasis: d.tipo === "parafrasis"
    title: "Fichar el pasaje"
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 34
    standardButtons: Kirigami.Dialog.NoButton

    Connections { target: studio.fichador; function onPedirDialogo() { raiz.open() } }

    // sin la × roja de la cabecera (el tema de iconos la pinta como un círculo rojo): se cierra con Esc o con «Cancelar»
    showCloseButton: false
    Shortcut { sequence: "F5"; enabled: raiz.opened && !raiz.f.ocupado; onActivated: raiz.f.simular() }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            Layout.fillWidth: true
            // textual o paráfrasis: dos opciones del mismo pozo, como los chips de la barra de la selección
            SelectorSegmentado {
                titulo: "Tipo de ficha"
                opciones: [{ clave: "textual", texto: "Textual", icono: "format-text-blockquote", descripcion: "La cita literal, con su página" },
                           { clave: "parafrasis", texto: "Paráfrasis", icono: "document-edit", descripcion: "Con sus palabras (120 como mucho)" }]
                actual: raiz.parafrasis ? "parafrasis" : "textual"
                onElegida: (clave) => raiz.f.fijar("tipo", clave)
            }
            Item { Layout.fillWidth: true }
            EtiquetaNivel {
                text: raiz.d.clave ? raiz.d.clave : "sin clave todavía"
                nivel: raiz.d.clave ? "" : "neutro"
                icono: "bookmarks"
            }
        }

        QQC2.Label {
            text: "«" + (raiz.d.literal || "") + "»"
            font.italic: true
            wrapMode: Text.Wrap
            maximumLineCount: 6
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true
            QQC2.TextField {
                Kirigami.FormData.label: "Página impresa:"
                Layout.fillWidth: true
                text: raiz.d.pagina || ""
                onEditingFinished: raiz.f.fijar("pagina", text)
            }
            QQC2.ComboBox {
                Kirigami.FormData.label: "Escrito:"
                Layout.fillWidth: true
                model: raiz.f.escritos
                textRole: "texto"
                valueRole: "carpeta"
                currentIndex: { for (let i = 0; i < raiz.f.escritos.length; ++i) if (raiz.f.escritos[i].carpeta === raiz.d.carpeta) return i; return -1 }
                onActivated: raiz.f.fijar("carpeta", currentValue)
            }
            QQC2.ComboBox {
                Kirigami.FormData.label: "Categoría:"
                Layout.fillWidth: true
                model: raiz.f.categorias
                currentIndex: raiz.f.categorias.indexOf(raiz.d.categoria || "")
                onActivated: raiz.f.fijar("categoria", currentText)
            }
            QQC2.TextField {
                Kirigami.FormData.label: "Uso:"
                Layout.fillWidth: true
                placeholderText: "Dónde y para qué la usará"
                text: raiz.d.uso || ""
                onEditingFinished: raiz.f.fijar("uso", text)
            }
            QQC2.TextArea {
                Kirigami.FormData.label: raiz.parafrasis ? "Fidelidad:" : "Análisis:"
                Layout.fillWidth: true
                Layout.minimumHeight: Kirigami.Units.gridUnit * 3
                wrapMode: TextEdit.Wrap
                placeholderText: raiz.parafrasis ? "Control de fidelidad (opcional)" : "Lo que piensa del pasaje (opcional)"
                text: raiz.d.analisis || ""
                onEditingFinished: raiz.f.fijar("analisis", text)
                Accessible.name: raiz.parafrasis ? "Control de fidelidad" : "Análisis"
            }
        }

        ColumnLayout {
            visible: raiz.parafrasis
            Layout.fillWidth: true
            RowLayout {
                QQC2.Label { text: "Paráfrasis, con sus palabras (120 como mucho)"; Layout.fillWidth: true }
                QQC2.Button { text: "Copiar el prompt"; icon.name: "edit-copy"; onClicked: raiz.f.copiarPrompt() }
                QQC2.Button { text: "Pegar lo de la IA"; icon.name: "edit-paste"; onClicked: raiz.f.pegarDeLaIa() }
            }
            QQC2.TextArea {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 5
                wrapMode: TextEdit.Wrap
                text: raiz.d.parafrasis || ""
                onEditingFinished: raiz.f.fijar("parafrasis", text)
                Accessible.name: "Paráfrasis"
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: raiz.d.ia === true
            type: Kirigami.MessageType.Warning
            text: "La propuso la IA: cotéjela con la página antes de citarla."
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: (raiz.s.archivo || raiz.s.error) ? true : false
            type: raiz.s.error ? Kirigami.MessageType.Error
                 : raiz.s.estado === "verificada_script" ? Kirigami.MessageType.Positive
                 : Kirigami.MessageType.Information
            text: raiz.s.error ? raiz.s.error
                 : (raiz.s.escrito ? "Guardada: " : "Se escribirá ") + (raiz.s.archivo || "")
                   + (raiz.s.estado === "verificada_script" ? ". El literal está en esa página."
                      : raiz.s.estado === "observada" ? ". El literal no está en esa página: revise la página."
                      : ". Queda por cotejar" + (raiz.s.detalle ? " (" + raiz.s.detalle + ")" : "") + ".")
                   + (raiz.s.nuevaFuente ? " El libro se añade a las fuentes del escrito." : "")
        }
        QQC2.BusyIndicator { visible: raiz.f.ocupado; running: visible; Layout.alignment: Qt.AlignHCenter }

        // las acciones: copiar y simular a la izquierda; guardar, la principal, con el relleno del acento
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.smallSpacing
            QQC2.Button {
                text: "Copiar la cita"
                icon.name: "edit-copy"
                flat: true
                enabled: raiz.f.cita !== ""
                onClicked: raiz.f.copiarCita()
            }
            Item { Layout.fillWidth: true }
            QQC2.Button { text: "Cancelar"; flat: true; onClicked: raiz.close() }
            QQC2.Button {
                text: "Simular"
                icon.name: "system-run"
                enabled: !raiz.f.ocupado
                onClicked: raiz.f.simular()
                QQC2.ToolTip.text: "Simular (F5): qué archivo escribiría y si el literal está en su página"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            BotonPrincipal {
                text: "Guardar la ficha"
                icon.name: "document-save"
                enabled: raiz.f.puedeGuardar && !raiz.f.ocupado
                onClicked: raiz.f.guardar()
            }
        }
    }
}
