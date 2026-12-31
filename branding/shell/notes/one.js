.pragma library
// A second screen has a bar and a centre of its own. The popups are drawn by
// whichever came first, and passed on when that one goes.
var all = [];
function join(o) { all.push(o); tell() }
function leave(o) { all = all.filter(x => x !== o); tell() }
function tell() { all.forEach((x, n) => { x.first = n === 0 }) }
