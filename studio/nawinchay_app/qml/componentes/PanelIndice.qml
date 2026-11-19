// PanelIndice.qml — a la izquierda de la hoja (maqueta aprobada): en un EPUB o un Markdown, su índice; en un PDF, su índice por
// títulos con la página impresa (si el PDF lo trae) y, debajo, sus hojas. Clic: ir ahí. Se marca dónde se está leyendo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    readonly property bool conSecciones: lector.formato === "pdf"
    spacing: 0

    Kirigami.Heading {
        level: 5
        visible: !raiz.conSecciones
        text: "Índice"
        Layout.margins: Kirigami.Units.largeSpacing
    }
    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        ListView {
            id: lista
            model: lector.indice
            clip: true
            // dónde se está: la última entrada que empieza en la hoja (o el capítulo) actual o antes (en el índice por
            // títulos, la sección que contiene la hoja; en las hojas, la hoja misma)
            currentIndex: {
                const aqui = lector.formato === "pdf" ? lector.hoja : lector.capitulo
                let mejor = -1
                for (let i = 0; i < count; ++i) {
                    const e = lector.indice[i]
                    if (!e) continue
                    if (raiz.conSecciones && e.seccion === "Hojas") { if (e.capitulo === aqui) return i; continue }
                    if (e.capitulo === aqui && !raiz.conSecciones) return i
                    if (raiz.conSecciones && e.capitulo <= aqui) mejor = i
                }
                return mejor
            }
            onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain)
            // el encabezado de cada parte («Índice», «Hojas») va en su primera fila: las secciones del ListView se repiten al
            // reposicionarse sobre un modelo de lista de JavaScript
            delegate: ColumnLayout {
                id: fila
                required property var modelData
                required property int index
                width: ListView.view.width
                spacing: 0
                Kirigami.ListSectionHeader {
                    Layout.fillWidth: true
                    visible: raiz.conSecciones && (fila.index === 0 || lector.indice[fila.index - 1].seccion !== fila.modelData.seccion)
                    text: fila.modelData.seccion || ""
                }
                QQC2.ItemDelegate {
                    Layout.fillWidth: true
                    highlighted: fila.ListView.isCurrentItem
                    leftPadding: Kirigami.Units.largeSpacing * (1 + Math.max(0, (fila.modelData.nivel || 1) - 1))
                    contentItem: RowLayout {
                        QQC2.Label { text: fila.modelData.titulo; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                        QQC2.Label { text: fila.modelData.pagina || ""; visible: text !== ""; opacity: 0.6; font.features: { "tnum": 1 } }
                    }
                    onClicked: lector.irAEntrada(fila.index)
                    Accessible.name: "Ir a " + fila.modelData.titulo
                }
            }
        }
    }
}
