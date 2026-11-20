// FondoDeFila.qml — el fondo de una fila que se elige (una entrada del índice, un estante, un libro, una técnica, una
// miniatura): tenue al pasar el ratón, teñida del acento con su marca a la izquierda cuando es la elegida, nunca un bloque
// lleno (en Lliphi Oscuro el acento es rojo y lo elegido parecería un error). Es el mismo acabado que las listas de
// gui-comun 4.2 (PanelNavegacion, TablaDatos); cuando la base exporte esa pieza, esta se retira.
//     background: FondoDeFila { elegida: …; encima: fila.hovered; pulsada: fila.pressed; foco: fila.visualFocus }
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: raiz
    property bool elegida: false
    property bool encima: false
    property bool pulsada: false
    property bool foco: false
    property bool marca: true          // la raya de acento a la izquierda de la elegida

    radius: Kirigami.Units.cornerRadius
    color: elegida ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, encima || pulsada ? 0.30 : 0.22)
         : pulsada ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.14)
         : encima ? Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.07)
         : "transparent"
    border.width: foco ? 1 : 0
    border.color: Kirigami.Theme.focusColor
    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }

    Rectangle {
        visible: raiz.elegida && raiz.marca
        anchors.left: parent.left
        anchors.leftMargin: Kirigami.Units.smallSpacing / 2
        anchors.verticalCenter: parent.verticalCenter
        width: Kirigami.Units.smallSpacing * 0.75
        height: Math.max(width, parent.height - Kirigami.Units.smallSpacing * 2.5)
        radius: width / 2
        color: Kirigami.Theme.highlightColor
    }
}
