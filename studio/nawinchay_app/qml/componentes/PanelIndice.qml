// PanelIndice.qml — el índice del EPUB (su nav o su NCX) o las hojas del PDF con su página impresa. Clic: ir ahí.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: raiz
    readonly property var lector: studio.lector
    spacing: 0

    Kirigami.Heading {
        level: 5
        text: lector.formato === "pdf" ? "Hojas" : "Índice"
        Layout.margins: Kirigami.Units.largeSpacing
    }
    QQC2.ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        ListView {
            id: lista
            model: lector.indice
            clip: true
            currentIndex: {
                for (let i = 0; i < count; ++i)
                    if (lector.indice[i].capitulo === (lector.formato === "pdf" ? lector.hoja : lector.capitulo)) return i
                return -1
            }
            onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain)
            delegate: QQC2.ItemDelegate {
                required property var modelData
                required property int index
                width: ListView.view.width
                highlighted: ListView.isCurrentItem
                leftPadding: Kirigami.Units.largeSpacing * (1 + Math.max(0, (modelData.nivel || 1) - 1))
                text: modelData.titulo
                contentItem: QQC2.Label { text: modelData.titulo; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                onClicked: lector.irACapitulo(modelData.capitulo)
                Accessible.name: "Ir a " + modelData.titulo
            }
        }
    }
}
