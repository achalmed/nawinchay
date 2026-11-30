// PanelGuia.qml — la lectura guiada por prompt: el tipo de documento, la técnica (antes, mientras y después de leer, y
// el cierre), la unidad (el pasaje, la hoja, la sección o el capítulo, la obra), lo que escribe quien lee antes de
// pedir nada, «Copiar el prompt», «Pegar lo de la IA» (marcado y por cotejar), «Guardar la sesión» en el diario y lo
// que sigue en el flujo. Las sesiones del libro, debajo. «Para un cuaderno» (2026-11-22): el prompt va al chat de un
// cuaderno de Gemini Notebook que ya tiene el PDF, y lo que devuelve se importa abajo («Del cuaderno de Gemini Notebook»,
// por `studio.cuaderno`). QML no escribe: todo va por `studio.guia` y `studio.cuaderno`.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ScrollView {
    id: raiz
    implicitWidth: 0            // el panel no pide ancho: se lo da el margen (ver `Perezoso` en PanelLateral.qml)
    readonly property var g: studio.guia
    readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property var momentos: {
        const grupos = []
        for (const t of raiz.g.tecnicas) {
            if (!grupos.length || grupos[grupos.length - 1].nombre !== t.momentoTexto) grupos.push({ nombre: t.momentoTexto, tecnicas: [] })
            grupos[grupos.length - 1].tecnicas.push(t)
        }
        return grupos
    }
    contentWidth: availableWidth

    ColumnLayout {
        // los márgenes del margen: el contenido no toca las pestañas ni el borde de la ventana
        width: raiz.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing
        Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            opacity: 0.7
            font: Kirigami.Theme.smallFont
            text: "Usted lee; la IA pregunta, aclara y contrasta. Escriba primero lo suyo y después copie el prompt."
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true
            QQC2.ComboBox {
                Kirigami.FormData.label: "Documento:"
                Layout.fillWidth: true
                model: raiz.g.perfiles
                textRole: "titulo"
                currentIndex: raiz.g.indicePerfil
                onActivated: (i) => raiz.g.elegirPerfil(raiz.g.perfiles[i].clave)
                Accessible.name: "Tipo de documento"
            }
            QQC2.Label {
                visible: raiz.g.perfilSugerido
                text: raiz.g.perfilPorCurso ? "es de un curso que toma" : "sugerido por el título"
                opacity: 0.7
                font: Kirigami.Theme.smallFont
            }
        }

        // el plan de la obra y lo que hay por hacer viven en su pestaña, «Plan» (2026-11-20, pedido del autor)
        QQC2.Label {
            Layout.fillWidth: true
            visible: raiz.g.tareasEnCurso.hay === true
            wrapMode: Text.Wrap
            font: Kirigami.Theme.smallFont
            color: Kirigami.Theme.disabledTextColor
            textFormat: Text.StyledText
            text: "Su plan: <b>" + (raiz.g.tareasEnCurso.hechas || 0) + " de " + ((raiz.g.tareasEnCurso.tareas || []).length) + "</b> tareas, en la pestaña «Plan»."
        }

        Kirigami.Heading { level: 4; text: "Técnica" }
        // 2026-11-19: cada momento (antes, mientras, después de leer, al cerrar la obra) es un grupo de verdad: una tarjeta
        // tenue con su insignia numerada, su nombre y cuántas técnicas trae; dentro, las técnicas con la elegida teñida
        Repeater {
            model: raiz.momentos
            delegate: Rectangle {
                id: grupo
                required property var modelData
                required property int index
                readonly property bool conElegida: modelData.tecnicas.some(t => t.clave === raiz.g.tecnica)
                Layout.fillWidth: true
                implicitHeight: columna.implicitHeight + Kirigami.Units.smallSpacing * 2
                radius: Kirigami.Units.cornerRadius * 2
                color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.05 : 0.035)
                border.width: 1
                border.color: grupo.conElegida ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.45)
                            : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, raiz.oscuro ? 0.12 : 0.10)
                Accessible.role: Accessible.Grouping
                Accessible.name: modelData.nombre
                ColumnLayout {
                    id: columna
                    anchors.fill: parent
                    anchors.margins: Kirigami.Units.smallSpacing
                    spacing: 0
                    RowLayout {          // la cabecera del grupo
                        Layout.fillWidth: true
                        Layout.margins: Kirigami.Units.smallSpacing
                        spacing: Kirigami.Units.smallSpacing * 2
                        Rectangle {
                            implicitWidth: Kirigami.Units.gridUnit * 1.2
                            implicitHeight: implicitWidth
                            radius: width / 2
                            color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, grupo.conElegida ? 0.35 : 0.16)
                            border.width: 1
                            border.color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.6)
                            QQC2.Label {
                                anchors.centerIn: parent
                                text: grupo.index + 1
                                font: Kirigami.Theme.smallFont
                            }
                        }
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: grupo.modelData.nombre
                            font.weight: Font.DemiBold
                            elide: Text.ElideRight
                        }
                        QQC2.Label {
                            text: grupo.modelData.tecnicas.length
                            font: Kirigami.Theme.smallFont
                            color: Kirigami.Theme.disabledTextColor
                        }
                    }
                    Repeater {
                        model: grupo.modelData.tecnicas
                        delegate: QQC2.ItemDelegate {
                            id: tecnica
                            required property var modelData
                            readonly property bool elegida: modelData.clave === raiz.g.tecnica
                            Layout.fillWidth: true
                            onClicked: raiz.g.elegirTecnica(modelData.clave)
                            Accessible.name: modelData.momentoTexto + ": " + modelData.titulo + (elegida ? ", elegida" : "")
                            leftPadding: Kirigami.Units.largeSpacing + Kirigami.Units.gridUnit * 1.2
                            // sin los márgenes que el estilo de KDE deja alrededor del fondo (la marca caía sobre el texto)
                            leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
                            topPadding: Kirigami.Units.smallSpacing * 1.5; bottomPadding: Kirigami.Units.smallSpacing * 1.5
                            background: FondoSeleccion { elegida: tecnica.elegida; sobre: tecnica.hovered; pulsada: tecnica.pressed; foco: tecnica.visualFocus }
                            contentItem: QQC2.Label {
                                text: tecnica.modelData.titulo
                                wrapMode: Text.WordWrap
                                maximumLineCount: 2
                                elide: Text.ElideRight
                                font.weight: tecnica.elegida ? Font.DemiBold : Font.Normal
                            }
                        }
                    }
                }
            }
        }

        Kirigami.FormLayout {
            Layout.fillWidth: true
            QQC2.ComboBox {
                Kirigami.FormData.label: "Sobre:"
                Layout.fillWidth: true
                model: raiz.g.unidades
                textRole: "texto"
                currentIndex: raiz.g.indiceUnidad
                enabled: count > 0
                onActivated: (i) => raiz.g.elegirUnidad(raiz.g.unidades[i].clave)
                Accessible.name: "Unidad que se lee"
            }
        }

        QQC2.TextArea {
            id: propio
            Layout.fillWidth: true
            Layout.minimumHeight: Kirigami.Units.gridUnit * 5
            placeholderText: raiz.g.tecnicaDatos.pide || ""
            wrapMode: TextEdit.Wrap
            text: raiz.g.propio
            onEditingFinished: raiz.g.fijarPropio(text)
            Accessible.name: "Lo que escribe quien lee"
        }

        QQC2.CheckBox {
            Layout.fillWidth: true
            text: "Para un cuaderno de Gemini Notebook (con el PDF de la obra)"
            checked: raiz.g.paraCuaderno
            onToggled: raiz.g.fijarParaCuaderno(checked)
            QQC2.ToolTip.text: "Dos piezas: las instrucciones del chat (la técnica, una vez, en ⋮ › Configure Chat › Custom del cuaderno) y la pregunta (sin el texto de la unidad: el cuaderno ya tiene el PDF). Se pide el pasaje literal de cada afirmación entre «…», para ubicarlo al importar"
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        }
        QQC2.Label {         // qué instrucciones tiene el chat del cuaderno, según lo último copiado
            Layout.fillWidth: true
            visible: raiz.g.paraCuaderno
            wrapMode: Text.Wrap
            font: Kirigami.Theme.smallFont
            color: raiz.g.instruccionesCuaderno === "otras" ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.disabledTextColor
            text: raiz.g.instruccionesCuaderno === "al_dia"
                  ? "El chat del cuaderno ya tiene las instrucciones de esta técnica: copie la pregunta."
                  : raiz.g.instruccionesCuaderno === "otras"
                    ? "El chat del cuaderno tiene las instrucciones de «" + raiz.g.instruccionesCuadernoDe + "»: copie las de esta técnica y péguelas en ⋮ › Configure Chat › Custom."
                    : "Primero, «Instrucciones del chat»: péguelas en el cuaderno, en ⋮ › Configure Chat › Custom, y guarde. Después, la pregunta."
        }

        Flow {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            QQC2.Button {
                visible: raiz.g.paraCuaderno
                text: "Instrucciones del chat"
                icon.name: "configure"
                onClicked: { raiz.g.fijarPropio(propio.text); raiz.g.copiarInstrucciones() }
                QQC2.ToolTip.text: "La técnica (y el perfil) para ⋮ › Configure Chat › Custom del cuaderno: hasta 10 000 caracteres, una vez por técnica"
                QQC2.ToolTip.visible: hovered
            }
            BotonPrincipal {
                text: raiz.g.paraCuaderno ? "Copiar la pregunta" : "Copiar el prompt"
                icon.name: "edit-copy"
                onClicked: { raiz.g.fijarPropio(propio.text); raiz.g.copiarPrompt() }
                QQC2.ToolTip.text: raiz.g.paraCuaderno ? "La entrada para la caja del chat del cuaderno (Ctrl+Alt+G)" : "Ctrl+Alt+G"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                visible: raiz.g.hayClaveDelCurso
                text: "Copiar la clave del curso"
                icon.name: "dialog-ok-apply"
                onClicked: raiz.g.copiarClaveDelCurso()
                QQC2.ToolTip.text: "La solución de esta evaluación, para pegarla en el chat después de responder sin mirar"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                visible: raiz.g.basesDelModulo > 0
                text: "Sus bases en Datafw Studio"
                icon.name: "office-chart-line"
                onClicked: raiz.g.abrirBasesEnDatafw()
                QQC2.ToolTip.text: "Abre las bases de datos de este módulo del curso como ejercicio, con el tema del curso en la celda"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                visible: studio.lector.formato === "pdf"
                text: raiz.g.extrayendo ? "Sacando las hojas…" : "PDF de esta sección"
                icon.name: "document-export"
                enabled: !raiz.g.extrayendo
                onClicked: raiz.g.pdfDeLaSeccion()
                QQC2.ToolTip.text: "Solo las hojas de la sección donde lee, en un PDF aparte para adjuntarlo al chat junto al prompt (con Raphi, en Descargas; se borra al salir)"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                text: "Pegar la respuesta"
                icon.name: "edit-paste"
                onClicked: ventanaPegar.abrir()
                QQC2.ToolTip.text: "Abre una ventanita para pegar lo que respondió la IA"
                QQC2.ToolTip.visible: hovered
            }
            QQC2.Button {
                text: "Guardar la sesión"
                icon.name: "document-save"
                QQC2.ToolTip.text: "Guarda en el diario del libro lo que usted escribió y la respuesta de la IA: queda en «Sesiones de este libro» para releerla y alimenta el mapa de lo leído de Biblioteca Studio"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                enabled: propio.text.trim() !== "" || raiz.g.respuesta !== ""
                onClicked: raiz.g.guardarSesion(propio.text)
            }
        }

        // la respuesta ya pegada, leída como documento (es Markdown: títulos, negritas, listas) y, en grande, en su ventana
        RowLayout {
            Layout.fillWidth: true
            visible: raiz.g.respuesta !== ""
            Kirigami.Heading { level: 4; text: "Lo que respondió la IA"; Layout.fillWidth: true }
            QQC2.ToolButton {
                text: "Leer en grande"
                icon.name: "view-fullscreen"
                onClicked: ventanaLeer.abrirActual()
            }
        }
        VistaTexto {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 18
            visible: raiz.g.respuesta !== ""
            markdown: true
            anchoLectura: Kirigami.Units.gridUnit * 40
            texto: raiz.g.respuesta
            nombreAccesible: "Lo que devolvió la IA"
        }
        RowLayout {          // lo de la IA, dicho en una línea discreta (antes, una franja de aviso que ocupaba medio panel)
            Layout.fillWidth: true
            visible: raiz.g.respuesta !== ""
            spacing: Kirigami.Units.smallSpacing
            Kirigami.Icon {
                source: "dialog-warning-symbolic"
                fallback: "dialog-warning"
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: implicitWidth
                isMask: true
                color: Kirigami.Theme.neutralTextColor
            }
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
                text: "Lo propuso la IA: cotéjelo con las páginas que cita."
            }
            QQC2.ToolButton {
                text: "Descartar"
                icon.name: "edit-delete"
                display: QQC2.AbstractButton.IconOnly
                onClicked: raiz.g.descartarRespuesta()
                QQC2.ToolTip.text: "Descartar la respuesta de la IA"
                QQC2.ToolTip.visible: hovered
                Accessible.name: "Descartar la respuesta de la IA"
            }
        }

        RowLayout {
            Layout.fillWidth: true
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font: Kirigami.Theme.smallFont
                text: "Lo que sigue: " + (raiz.g.tecnicaDatos.sigue || "")
            }
            QQC2.Button {
                visible: (raiz.g.tecnicaDatos.panel || "") !== ""
                text: "Ir"
                icon.name: "go-next"
                onClicked: raiz.g.seguir()
                Accessible.name: "Ir al paso que sigue"
            }
        }

        // 2026-11-22: lo que vuelve del cuaderno (respuestas, notas, guías, tarjetas), con cada pasaje ubicado en este libro
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            Kirigami.Heading { level: 4; text: "Del cuaderno de Gemini Notebook"; Layout.fillWidth: true; elide: Text.ElideRight }
            QQC2.Button {
                text: "Importar…"
                icon.name: "document-import"
                enabled: studio.lector.abierto
                onClicked: ventanaImportar.abrir()
                QQC2.ToolTip.text: "Pegue lo que copió del cuaderno (una respuesta, una nota, una guía de estudio o las tarjetas en CSV): cada pasaje que cita se busca en este libro"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: studio.cuaderno.importaciones.length === 0
            wrapMode: Text.Wrap
            font: Kirigami.Theme.smallFont
            opacity: 0.7
            text: "Suba el PDF de este libro a su cuaderno, pregunte allí con el prompt «Para un cuaderno» y traiga aquí lo que responda."
        }
        Repeater {
            model: studio.cuaderno.importaciones
            delegate: Kirigami.AbstractCard {
                id: tarjetaImp
                required property var modelData
                Layout.fillWidth: true
                contentItem: ColumnLayout {
                    spacing: 2
                    RowLayout {
                        QQC2.Label { text: tarjetaImp.modelData.titulo; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                        QQC2.ToolButton {
                            text: "Revisar"
                            icon.name: "document-preview"
                            onClicked: ventanaCuaderno.abrir(tarjetaImp.modelData)
                            QQC2.ToolTip.text: "Cada pasaje con su lugar en este libro, para ir a él o ficharlo"
                            QQC2.ToolTip.visible: hovered
                        }
                        QQC2.ToolButton {
                            icon.name: "edit-delete"
                            onClicked: studio.cuaderno.quitar(tarjetaImp.modelData.id)
                            Accessible.name: "Quitar lo importado"
                            QQC2.ToolTip.text: "Quitar lo importado del diario"
                            QQC2.ToolTip.visible: hovered
                        }
                    }
                    QQC2.Label {
                        text: tarjetaImp.modelData.fecha + " · " + tarjetaImp.modelData.resumen
                        opacity: 0.7
                        font: Kirigami.Theme.smallFont
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                }
            }
        }

        Kirigami.Heading { level: 4; text: "Sesiones de este libro"; visible: raiz.g.sesiones.length > 0 }
        Repeater {
            model: raiz.g.sesiones
            delegate: Kirigami.AbstractCard {
                id: tarjeta
                required property var modelData
                Layout.fillWidth: true
                contentItem: ColumnLayout {
                    spacing: 2
                    RowLayout {
                        QQC2.Label { text: tarjeta.modelData.titulo; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                        QQC2.ToolButton {
                            visible: tarjeta.modelData.ia
                            text: "Leer"
                            icon.name: "document-preview"
                            onClicked: ventanaLeer.leer(tarjeta.modelData)
                            QQC2.ToolTip.text: "Leer la respuesta de la IA de esta sesión (tarjetas y texto completo)"
                            QQC2.ToolTip.visible: hovered
                        }
                        QQC2.ToolButton {
                            icon.name: "edit-delete"
                            onClicked: raiz.g.quitarSesion(tarjeta.modelData.id)
                            Accessible.name: "Quitar la sesión"
                            QQC2.ToolTip.text: "Quitar la sesión del diario"
                            QQC2.ToolTip.visible: hovered
                        }
                    }
                    QQC2.Label {
                        text: tarjeta.modelData.fecha + " · " + tarjeta.modelData.lugar + (tarjeta.modelData.ia ? " · con respuesta de la IA" : "")
                        opacity: 0.7
                        font: Kirigami.Theme.smallFont
                        wrapMode: Text.Wrap
                        Layout.fillWidth: true
                    }
                    QQC2.Label {
                        visible: tarjeta.modelData.propio !== ""
                        text: tarjeta.modelData.propio
                        wrapMode: Text.Wrap
                        maximumLineCount: 4
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }
            }
        }
    }

    // 2026-11-19: «Pegar la respuesta» abre esta ventanita: se pega (Ctrl+V; ya trae el portapapeles si no es el prompt)
    // y se sigue
    Kirigami.Dialog {
        id: ventanaPegar
        parent: QQC2.Overlay.overlay
        title: "La respuesta de la IA"
        showCloseButton: false
        preferredWidth: Kirigami.Units.gridUnit * 28
        padding: Kirigami.Units.largeSpacing
        function abrir() {
            texto.text = ""
            open()
            texto.forceActiveFocus()
            texto.paste()
            if (texto.text.indexOf("<entrada>") >= 0) texto.text = ""          // era el prompt: que pegue la respuesta
        }
        // usarla la guarda ya como sesión (no se pierde al elegir otra técnica) y la abre para leerla
        function usar() {
            const id = raiz.g.usarRespuesta(texto.text, propio.text)
            close()
            const s = id ? raiz.g.sesiones.find(x => x.id === id) : null
            if (s) ventanaLeer.leer(s)
            else if (raiz.g.respuesta !== "") ventanaLeer.abrirActual()
        }
        ColumnLayout {
            spacing: Kirigami.Units.smallSpacing
            QQC2.ScrollView {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 12
                QQC2.TextArea {
                    id: texto
                    wrapMode: TextEdit.Wrap
                    placeholderText: "Pegue aquí lo que respondió la IA (Ctrl+V)"
                    Accessible.name: "La respuesta de la IA"
                }
            }
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
                text: "Se guarda con la sesión, marcada como de la IA: cotéjela con las páginas que cita."
            }
        }
        customFooterActions: [
            Kirigami.Action { text: "Cancelar"; onTriggered: ventanaPegar.close() },
            Kirigami.Action { text: "Usar esta respuesta"; icon.name: "dialog-ok-apply"; enabled: texto.text.trim() !== ""; onTriggered: ventanaPegar.usar() }
        ]
    }

    // la respuesta para leerla con calma: una ventana grande con el documento en su columna de lectura. Un Popup propio
    // (no Kirigami.Dialog, que envuelve el contenido en su desplazamiento y daba dos barras): una sola barra, la del texto
    QQC2.Popup {
        id: ventanaLeer
        objectName: "ventanaLeer"
        parent: QQC2.Overlay.overlay
        modal: true
        dim: true
        focus: true
        closePolicy: QQC2.Popup.CloseOnEscape
        width: Math.min(Kirigami.Units.gridUnit * 48, parent ? parent.width - Kirigami.Units.gridUnit * 2 : Kirigami.Units.gridUnit * 48)
        height: parent ? parent.height - Kirigami.Units.gridUnit * 3 : Kirigami.Units.gridUnit * 36
        x: parent ? Math.round((parent.width - width) / 2) : 0
        y: parent ? Math.round((parent.height - height) / 2) : 0
        padding: 0
        readonly property bool oscuro: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
        Kirigami.Theme.colorSet: Kirigami.Theme.View
        Kirigami.Theme.inherit: false
        background: Kirigami.ShadowedRectangle {
            color: Kirigami.Theme.backgroundColor
            radius: Kirigami.Units.cornerRadius * 2
            border.width: 1
            border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, ventanaLeer.oscuro ? 0.22 : 0.16)
            shadow.size: Kirigami.Units.gridUnit * 1.5
            shadow.yOffset: Kirigami.Units.smallSpacing
            shadow.color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, ventanaLeer.oscuro ? 4 : 2.5), ventanaLeer.oscuro ? 0.65 : 0.35)
        }
        QQC2.Overlay.modal: Rectangle { color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, 3), 0.4) }

        property string vista: "tarjetas"
        // lo que se lee: la respuesta en curso (por omisión) o la de una sesión guardada (`leer(sesion)`)
        property string respuesta: ""
        property var estructura: ({})
        property bool guardada: false
        property string idSesion: ""
        function abrirActual() { respuesta = raiz.g.respuesta; estructura = raiz.g.estructura; guardada = false; idSesion = ""; open() }
        function leer(sesion) { respuesta = sesion.respuesta || ""; estructura = sesion.estructura || {}; guardada = true; idSesion = sesion.id; open() }
        // tras responder en una tarjeta, la estructura se relee (en curso o de la sesión guardada)
        function releer() {
            if (idSesion === "") estructura = raiz.g.estructura
            else { const s = raiz.g.sesiones.find(x => x.id === idSesion); if (s) estructura = s.estructura || {} }
        }
        onOpened: vista = (estructura.captado || estructura.conceptos || estructura.tareas) ? "tarjetas" : "texto"

        contentItem: ColumnLayout {
            spacing: 0
            // la cabecera: el título, el selector de vista y el cierre
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.largeSpacing
                Kirigami.Heading { level: 3; text: "Lo que respondió la IA"; Layout.fillWidth: true; elide: Text.ElideRight }
                SelectorSegmentado {
                    opciones: [{ clave: "tarjetas", texto: "Tarjetas", icono: "view-list-details" }, { clave: "texto", texto: "Texto completo", icono: "text-x-generic" }]
                    actual: ventanaLeer.vista
                    onElegida: clave => ventanaLeer.vista = clave
                }
                BotonCierre { text: "Cerrar (Esc)"; onClicked: ventanaLeer.close() }
            }
            Kirigami.Separator { Layout.fillWidth: true }
            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: ventanaLeer.vista === "tarjetas" ? 0 : 1
                TarjetasRespuesta {
                    estructura: ventanaLeer.estructura
                    onRespondido: (clave, pregunta, texto) => { raiz.g.responder(ventanaLeer.idSesion, clave, pregunta, texto); ventanaLeer.releer() }
                    onTareaMarcada: (titulo, hecha) => { raiz.g.marcarTarea(ventanaLeer.idSesion, titulo, hecha); ventanaLeer.releer() }
                    onTareaEscrita: (titulo, texto) => { raiz.g.cumplirEscribiendo(ventanaLeer.idSesion, titulo, texto); ventanaLeer.releer() }
                    onIrALugar: lugar => { raiz.g.irALugar(lugar); ventanaLeer.close() }
                    onAbrirPanel: nombre => { raiz.g.abrirPanel(nombre); ventanaLeer.close() }
                    onHacerTecnica: clave => { raiz.g.elegirTecnica(clave); ventanaLeer.close() }
                    onIrAPasaje: texto => { studio.lector.buscarEnLibro(texto); ventanaLeer.close() }
                    leftPadding: Kirigami.Units.largeSpacing * 2; rightPadding: Kirigami.Units.largeSpacing * 2
                    topPadding: Kirigami.Units.largeSpacing
                }
                VistaTexto {
                    markdown: true
                    anchoLectura: Kirigami.Units.gridUnit * 40
                    // «[hoja 1 ¶1]» → «[hoja 1, párr. 1]»
                    texto: ventanaLeer.respuesta.replace(/(\d)?\s*¶\s*(\d+)/g, (m, d, n) => d ? d + ", párr. " + n : " párr. " + n)
                    nombreAccesible: "Lo que devolvió la IA"
                }
            }
            Kirigami.Separator { Layout.fillWidth: true }
            // el pie: lo propuesto por la IA y las dos salidas
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                QQC2.Label {
                    Layout.fillWidth: true
                    text: "Lo propuso la IA: cotéjelo con las páginas que cita."
                    font: Kirigami.Theme.smallFont
                    color: Kirigami.Theme.disabledTextColor
                    elide: Text.ElideRight
                }
                QQC2.Button {
                    visible: !ventanaLeer.guardada
                    text: "Descartar"
                    icon.name: "edit-delete"
                    onClicked: { raiz.g.descartarRespuesta(); ventanaLeer.close() }
                }
                BotonPrincipal { text: "Seguir leyendo"; icon.name: "dialog-ok-apply"; onClicked: ventanaLeer.close() }
            }
        }
    }

    // 2026-11-22: «Importar…» del cuaderno: se pega lo copiado (o el CSV de las tarjetas), se dice qué es y se importa
    Kirigami.Dialog {
        id: ventanaImportar
        parent: QQC2.Overlay.overlay
        title: "Importar del cuaderno de Gemini Notebook"
        showCloseButton: false
        preferredWidth: Kirigami.Units.gridUnit * 30
        padding: Kirigami.Units.largeSpacing
        function abrir() {
            pegado.text = ""
            titulo.text = ""
            tipo.currentIndex = 0
            open()
            pegado.forceActiveFocus()
            pegado.paste()
            if (pegado.text.indexOf("<entrada>") >= 0) pegado.text = ""          // era el prompt: que pegue lo que volvió
        }
        function importar() {
            const id = studio.cuaderno.importar(pegado.text, studio.cuaderno.tipos[tipo.currentIndex].clave, titulo.text)
            if (id === "") return
            close()
            const imp = studio.cuaderno.importaciones.find(x => x.id === id)
            if (imp) ventanaCuaderno.abrir(imp)
        }
        ColumnLayout {
            spacing: Kirigami.Units.smallSpacing
            RowLayout {
                Layout.fillWidth: true
                QQC2.ComboBox {
                    id: tipo
                    model: studio.cuaderno.tipos
                    textRole: "titulo"
                    Accessible.name: "Qué se importa"
                }
                QQC2.TextField {
                    id: titulo
                    Layout.fillWidth: true
                    placeholderText: "Título (opcional): la pregunta, la guía…"
                    Accessible.name: "Título de lo importado"
                }
            }
            QQC2.ScrollView {
                Layout.fillWidth: true
                Layout.preferredHeight: Kirigami.Units.gridUnit * 12
                QQC2.TextArea {
                    id: pegado
                    wrapMode: TextEdit.Wrap
                    placeholderText: "Pegue aquí lo que copió del cuaderno (Ctrl+V)"
                    Accessible.name: "Lo que devolvió el cuaderno"
                }
            }
            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
                text: "Copiar del cuaderno no lleva el texto de sus citas, solo sus números: se ubican los pasajes entre «…» (los pide el prompt «Para un cuaderno») o los que dejan las extensiones que abren cada cita. Queda en el diario como de la IA y por cotejar."
            }
        }
        customFooterActions: [
            Kirigami.Action { text: "Cancelar"; onTriggered: ventanaImportar.close() },
            Kirigami.Action { text: "Importar"; icon.name: "document-import"; enabled: pegado.text.trim() !== ""; onTriggered: ventanaImportar.importar() }
        ]
    }

    VentanaCuaderno { id: ventanaCuaderno }
}
