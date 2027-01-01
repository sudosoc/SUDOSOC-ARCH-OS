import QtQuick
import com.sudosoc.glass

// Blur behind the sheet. In a file of its own because the library is built on
// the machine: where it is missing, the sheet comes without blur.
Item {
    Glass { id: g }
    readonly property bool can: g.can()
    function all(win, on) { g.behind(win, on) }
    function part(win, on, x, y, w, h, round) { g.behind(win, on, x, y, w, h, round) }
}
