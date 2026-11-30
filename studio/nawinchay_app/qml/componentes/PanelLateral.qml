// PanelLateral.qml — el margen con sus pestañas: Glosas (lo anotado por todos los lectores), Pasadas (C3.4), Obra (la
// ficha de obra, C3.1), Repaso (Leitner, C3.2), Horas (las horas de todos los lectores) y Guía (la lectura guiada por
// prompt). Ctrl+Alt+1 a Ctrl+Alt+6. Las pestañas son un selector segmentado (el acabado de la familia) en una cabecera del
// mismo alto que la barra de la hoja y la del índice; si el margen es tan angosto que no caben, un desplegable.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

ColumnLayout {
    id: raiz
    readonly property var espacio: studio.espacio
    readonly property var opciones: espacio.paneles.map((p, i) => ({ clave: p.nombre, texto: p.texto, atajo: "Ctrl+Alt+" + (i + 1) }))
    spacing: 0

    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.5
        Layout.leftMargin: Kirigami.Units.smallSpacing
        Layout.rightMargin: Kirigami.Units.smallSpacing
        SelectorSegmentado {
            id: pestanas
            titulo: "Paneles del margen"
            compacto: true
            visible: implicitWidth <= raiz.width - Kirigami.Units.smallSpacing * 2
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            Layout.fillWidth: false
            opciones: raiz.opciones
            actual: raiz.espacio.panel
            onElegida: (clave) => raiz.espacio.fijarPanel(clave)
        }
        QQC2.ComboBox {
            visible: !pestanas.visible
            Layout.fillWidth: true
            model: raiz.opciones
            textRole: "texto"
            valueRole: "clave"
            currentIndex: raiz.espacio.indicePanel
            onActivated: raiz.espacio.fijarPanel(currentValue)
            Accessible.name: "Panel del margen"
        }
    }
    Kirigami.Separator { Layout.fillWidth: true }
    // Cada panel se arma la primera vez que se mira, y desde entonces se queda armado (conserva lo escrito y lo
    // desplegado). Armarlos los siete al abrir la ventana costaba segundos y, lo que es peor, varios preguntan al
    // disco al nacer —«Obra», «Repaso» y «Plan»— mientras la biblioteca se está leyendo en su hilo; en una sesión se
    // usan uno o dos.
    StackLayout {
        id: pila
        Layout.fillWidth: true
        Layout.fillHeight: true
        currentIndex: espacio.indicePanel
        Perezoso { indice: 0; archivo: "PanelGlosas.qml" }
        Perezoso { indice: 1; archivo: "PanelPasadas.qml" }
        Perezoso { indice: 2; archivo: "PanelObra.qml" }
        Perezoso { indice: 3; archivo: "PanelRepaso.qml" }
        Perezoso { indice: 4; archivo: "PanelEstadisticas.qml" }
        Perezoso { indice: 5; archivo: "PanelGuia.qml" }
        Perezoso { indice: 6; archivo: "PanelPlan.qml" }
    }

    // La casilla de un panel en la pila. El Loader va **dentro** de un Item y no en su lugar: un Loader pide para sí
    // lo que pide lo que carga, y lo que carga lo toma de él, así que los `ScrollView` de los paneles entraban en
    // bucle de ligaduras («Binding loop … implicitWidth»). Un Item no pide nada y el panel se ajusta a la casilla.
    component Perezoso: Item {
        id: casilla
        required property int indice
        property string archivo: ""
        // Una vez armado, se queda armado: conserva lo escrito y lo desplegado.
        readonly property bool mirado: pila.currentIndex === indice
        property bool armado: false
        onMiradoChanged: if (mirado) armado = true
        Component.onCompleted: if (mirado) armado = true
        Layout.fillWidth: true
        Layout.fillHeight: true
        Loader {
            anchors.fill: parent
            active: casilla.armado
            source: casilla.archivo
        }
    }
}
