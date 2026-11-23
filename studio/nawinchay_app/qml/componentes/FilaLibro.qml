// FilaLibro.qml — un libro en la Biblioteca (maqueta aprobada): la tapa (la portada de Calibre o el icono de su formato);
// el título; «autores · año · formato» (la clave de cita, no: solo sirve para buscar); la barra de avance con la marca de aquí (acento) y la del lector que va
// delante (tenue); el estado («Aquí, p. 47 (hoja 59) · KOReader, hoja 31 · pasada 2 en curso» o «KOReader va delante: …»
// con «Seguir ahí»); a la derecha, las horas, los subrayados y lo que queda sin ficha. Clic: abrirlo donde quedó. Clic
// derecho, la tecla Menú o una pulsación larga: su menú (retirar de «Leyendo ahora», olvidar, Dolphin, Okular). Un archivo que
// ya no está en su ruta se ve tenue, pero su menú sigue a mano para retirarlo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.ItemDelegate {
    id: raiz
    property var fila: ({})
    property bool angosto: false
    signal abrir()
    signal seguir()
    signal menu()

    // el libro abierto en la lectura: su fila va teñida del acento, con su marca (como lo elegido en las listas de la familia)
    readonly property bool elegida: !!studio.lector.abierto && !!fila.ruta && fila.ruta === studio.lector.ruta

    Layout.leftMargin: Kirigami.Units.largeSpacing
    Layout.rightMargin: Kirigami.Units.largeSpacing
    opacity: fila.existe === false ? 0.55 : 1
    onClicked: raiz.abrir()
    onPressAndHold: raiz.menu()
    Keys.onMenuPressed: raiz.menu()
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: raiz.menu()
    }
    Accessible.name: "Abrir " + (fila.titulo || "") + (elegida ? ", abierto" : "")
    hoverEnabled: true
    topPadding: Kirigami.Units.largeSpacing
    bottomPadding: Kirigami.Units.largeSpacing
    leftPadding: Kirigami.Units.largeSpacing
    rightPadding: Kirigami.Units.largeSpacing
    // sin los márgenes que el estilo de KDE deja alrededor del fondo: el fondo es la fila entera y
    // el contenido respeta su relleno (con ellos, la marca de lo elegido caía encima del texto)
    leftInset: 0; rightInset: 0; topInset: 0; bottomInset: 0
    background: FondoSeleccion { elegida: raiz.elegida; sobre: raiz.hovered; pulsada: raiz.pressed; foco: raiz.visualFocus }

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        // la tapa: la portada de Calibre o, sin ella, un lomo del tema con el icono de su formato; papel con su sombra
        Kirigami.ShadowedRectangle {
            Layout.preferredWidth: Kirigami.Units.gridUnit * (raiz.angosto ? 2.5 : 3)
            Layout.preferredHeight: Layout.preferredWidth * 1.4
            Layout.alignment: Qt.AlignTop
            radius: Kirigami.Units.cornerRadius
            color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.07)
            border.width: 1
            border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.14)
            shadow.size: Kirigami.Units.smallSpacing * 2
            shadow.yOffset: 1
            shadow.color: Qt.alpha(Qt.darker(Kirigami.Theme.backgroundColor, 2.5), 0.3)
            Image {
                id: tapa
                anchors.fill: parent
                anchors.margins: 1
                source: raiz.fila.portada || ""
                visible: status === Image.Ready
                fillMode: Image.PreserveAspectCrop
                sourceSize.width: width * 2
                asynchronous: true
                cache: true
            }
            ColumnLayout {
                anchors.centerIn: parent
                visible: !tapa.visible
                spacing: 0
                Kirigami.Icon {
                    Layout.alignment: Qt.AlignHCenter
                    source: raiz.fila.icono || "application-pdf"
                    isMask: true
                    color: Kirigami.Theme.textColor
                    opacity: 0.55
                    implicitWidth: Kirigami.Units.iconSizes.smallMedium
                    implicitHeight: implicitWidth
                }
                QQC2.Label {
                    Layout.alignment: Qt.AlignHCenter
                    text: (raiz.fila.formato || "").toUpperCase()
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    font.weight: Font.DemiBold
                    opacity: 0.55
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing / 2
            QQC2.Label { text: raiz.fila.titulo || ""; font.weight: Font.DemiBold; font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.08; elide: Text.ElideRight; Layout.fillWidth: true }
            QQC2.Label { text: raiz.fila.detalle || ""; opacity: 0.7; elide: Text.ElideRight; Layout.fillWidth: true }

            // la barra: lo leído aquí (el acento) y la marca del lector que va delante (tenue), a todo el ancho de la fila
            Item {
                Layout.fillWidth: true
                Layout.topMargin: Kirigami.Units.smallSpacing / 2
                Layout.preferredHeight: Kirigami.Units.smallSpacing * 2.5
                visible: (raiz.fila.fraccion || 0) > 0 || (raiz.fila.fraccionOtro || -1) >= 0
                Rectangle {
                    id: riel
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width
                    height: Kirigami.Units.smallSpacing
                    radius: height / 2
                    color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.12)
                    Rectangle {
                        width: Math.max(parent.height, parent.width * Math.min(1, raiz.fila.fraccion || 0))
                        visible: (raiz.fila.fraccion || 0) > 0
                        height: parent.height
                        radius: parent.radius
                        color: Kirigami.Theme.highlightColor
                    }
                }
                Rectangle {          // el otro lector: un punto con borde, encima del riel
                    visible: (raiz.fila.fraccionOtro || -1) >= 0
                    width: Kirigami.Units.smallSpacing * 2.5
                    height: width
                    radius: width / 2
                    x: parent.width * Math.min(1, Math.max(0, raiz.fila.fraccionOtro || 0)) - width / 2
                    anchors.verticalCenter: parent.verticalCenter
                    color: Kirigami.Theme.backgroundColor
                    border.width: 2
                    border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.5)
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing
                QQC2.Label {
                    text: raiz.fila.estado || ""
                    visible: text !== ""
                    opacity: 0.7
                    elide: Text.ElideRight
                    Layout.fillWidth: !seguirAhi.visible
                    Layout.maximumWidth: seguirAhi.visible ? implicitWidth : -1
                }
                QQC2.Button {
                    id: seguirAhi
                    visible: !!(raiz.fila.seguir && raiz.fila.seguir.origen)
                    text: "Seguir ahí"
                    flat: true
                    icon.name: "go-jump"
                    onClicked: raiz.seguir()
                    Accessible.name: "Seguir donde va " + (raiz.fila.seguir ? raiz.fila.seguir.origen : "")
                }
                Item { Layout.fillWidth: seguirAhi.visible }
            }
            QQC2.Label {              // a ancho de celular, las cifras debajo
                visible: raiz.angosto
                text: [raiz.fila.tiempo].concat(raiz.fila.metricas || []).filter(x => x).join(" · ")
                opacity: 0.7
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }

        ColumnLayout {
            visible: !raiz.angosto
            Layout.alignment: Qt.AlignTop | Qt.AlignRight
            spacing: Kirigami.Units.smallSpacing / 2
            QQC2.Label { text: raiz.fila.tiempo || ""; font.weight: Font.DemiBold; visible: text !== ""; Layout.alignment: Qt.AlignRight; font.features: { "tnum": 1 } }
            // las cifras como etiquetas: lo que queda sin ficha, del color de lo pendiente
            Repeater {
                model: raiz.fila.metricas || []
                EtiquetaNivel {
                    required property string modelData
                    text: modelData
                    nivel: modelData.indexOf("sin ficha") >= 0 ? "neutro" : ""
                    Layout.alignment: Qt.AlignRight
                }
            }
        }
    }
}
