// AjustesLectura.qml — «Aa» de un libro de flujo (maqueta aprobada): la fuente (la del tema o una de lectura instalada), el
// tamaño, el interlineado, el ancho de la columna (en caracteres) y el fondo (papel, tema o sepia). Se guarda al momento.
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
    }
}
