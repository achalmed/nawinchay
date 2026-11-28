// AjustesLectura.qml — «Aa» de un libro de flujo (maqueta aprobada): la fuente (la del tema o una de lectura instalada), el
// tamaño, el interlineado, el espaciado de letras y de palabras, el ancho de la columna (en caracteres), el fondo (papel,
// tema o sepia) y el enfoque de línea. Se guarda al momento. Lo del Lector inmersivo (espaciado y enfoque) entró con
// decisiones §2.14; las fuentes de legibilidad (Andika, Atkinson Hyperlegible, OpenDyslexic) salen en la lista de fuentes
// si están instaladas, sin ningún trato especial.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.Popup {
    id: raiz
    readonly property var lector: studio.lector
    padding: Kirigami.Units.largeSpacing
    width: Kirigami.Units.gridUnit * 19
    // la superficie flotante de la familia (radio, borde y sombra del tema), como la barra de la selección
    background: BarraFlotante {}

    contentItem: Kirigami.FormLayout {
        QQC2.ComboBox {
            Kirigami.FormData.label: "Fuente:"
            Layout.fillWidth: true
            model: raiz.lector.fuentes
            textRole: "texto"
            valueRole: "familia"
            currentIndex: { for (let i = 0; i < raiz.lector.fuentes.length; ++i) if (raiz.lector.fuentes[i].familia === raiz.lector.fuente) return i; return 0 }
            onActivated: raiz.lector.fijarFuente(currentValue)
        }
        RowLayout {
            Kirigami.FormData.label: "Tamaño:"
            QQC2.ToolButton { icon.name: "list-remove"; onClicked: raiz.lector.fijarTamanoLetra(raiz.lector.tamanoLetra - 1); Accessible.name: "Letra más pequeña" }
            QQC2.Label { text: Math.round(raiz.lector.tamanoLetra) + " pt"; font.features: { "tnum": 1 }; horizontalAlignment: Text.AlignHCenter; Layout.minimumWidth: Kirigami.Units.gridUnit * 2.5 }
            QQC2.ToolButton { icon.name: "list-add"; onClicked: raiz.lector.fijarTamanoLetra(raiz.lector.tamanoLetra + 1); Accessible.name: "Letra más grande" }
        }
        RowLayout {
            Kirigami.FormData.label: "Interlineado:"
            QQC2.ToolButton { icon.name: "list-remove"; onClicked: raiz.lector.fijarInterlineado(raiz.lector.interlineado - 0.1); Accessible.name: "Menos interlineado" }
            QQC2.Label { text: raiz.lector.interlineado.toLocaleString(Qt.locale(), "f", 1); font.features: { "tnum": 1 }; horizontalAlignment: Text.AlignHCenter; Layout.minimumWidth: Kirigami.Units.gridUnit * 2.5 }
            QQC2.ToolButton { icon.name: "list-add"; onClicked: raiz.lector.fijarInterlineado(raiz.lector.interlineado + 0.1); Accessible.name: "Más interlineado" }
        }
        // el espaciado del Lector inmersivo: separar letras y palabras ayuda a quien se salta renglones. Es formato del
        // documento (lo aplica `pintarFlujo`), así que no corre las posiciones de las glosas ni las de la voz.
        RowLayout {
            Kirigami.FormData.label: "Letras:"
            QQC2.ToolButton { icon.name: "list-remove"; onClicked: raiz.lector.fijarEspaciadoLetras(raiz.lector.espaciadoLetras - 0.05); Accessible.name: "Menos espacio entre letras" }
            QQC2.Label { text: raiz.lector.espaciadoLetras.toLocaleString(Qt.locale(), "f", 2); font.features: { "tnum": 1 }; horizontalAlignment: Text.AlignHCenter; Layout.minimumWidth: Kirigami.Units.gridUnit * 2.5 }
            QQC2.ToolButton { icon.name: "list-add"; onClicked: raiz.lector.fijarEspaciadoLetras(raiz.lector.espaciadoLetras + 0.05); Accessible.name: "Más espacio entre letras" }
        }
        RowLayout {
            Kirigami.FormData.label: "Palabras:"
            QQC2.ToolButton { icon.name: "list-remove"; onClicked: raiz.lector.fijarEspaciadoPalabras(raiz.lector.espaciadoPalabras - 0.05); Accessible.name: "Menos espacio entre palabras" }
            QQC2.Label { text: raiz.lector.espaciadoPalabras.toLocaleString(Qt.locale(), "f", 2); font.features: { "tnum": 1 }; horizontalAlignment: Text.AlignHCenter; Layout.minimumWidth: Kirigami.Units.gridUnit * 2.5 }
            QQC2.ToolButton { icon.name: "list-add"; onClicked: raiz.lector.fijarEspaciadoPalabras(raiz.lector.espaciadoPalabras + 0.05); Accessible.name: "Más espacio entre palabras" }
        }
        RowLayout {
            Kirigami.FormData.label: "Columna:"
            QQC2.ToolButton { icon.name: "list-remove"; onClicked: raiz.lector.fijarColumna(raiz.lector.columna - 2); Accessible.name: "Columna más angosta" }
            QQC2.Label { text: raiz.lector.columna + " em"; font.features: { "tnum": 1 }; horizontalAlignment: Text.AlignHCenter; Layout.minimumWidth: Kirigami.Units.gridUnit * 2.5 }
            QQC2.ToolButton { icon.name: "list-add"; onClicked: raiz.lector.fijarColumna(raiz.lector.columna + 2); Accessible.name: "Columna más ancha" }
        }
        // el fondo: tres muestras (su color es un dato del lector) en un pozo, como los chips de la barra
        SelectorSegmentado {
            Kirigami.FormData.label: "Fondo:"
            titulo: "Fondo"
            compacto: true
            opciones: raiz.lector.fondos.map(f => ({ clave: f.clave, texto: f.texto, color: f.color || "" }))
            actual: raiz.lector.fondo
            onElegida: (clave) => raiz.lector.fijarFondo(clave)
        }
        // el enfoque de línea del Lector inmersivo: un velo deja ver una, tres o cinco líneas (su color es un dato)
        SelectorSegmentado {
            Kirigami.FormData.label: "Enfoque:"
            titulo: "Enfoque de línea"
            compacto: true
            opciones: raiz.lector.enfoques.map(e => ({ clave: String(e.lineas), texto: e.lineas === 0 ? "No" : String(e.lineas),
                                                       descripcion: e.texto }))
            actual: String(raiz.lector.enfoqueLineas)
            onElegida: (clave) => raiz.lector.fijarEnfoqueLineas(parseInt(clave))
        }
    }
}
