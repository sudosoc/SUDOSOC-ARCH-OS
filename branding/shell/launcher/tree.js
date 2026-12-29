.pragma library
// The tabs of the menu: ours, the security tools, and the user's own, with his
// changes laid over them. What he changed is kept apart from what we ship, so a
// new version can add tools without undoing anything of his.
//   own    [{id, up, name, glyph}]            tabs he made; up is "" at the top
//   edit   {id: {name, glyph, add, hide}}     changes to any tab
//   order  {up: [id, ...]}
var BASE = [
    { id: "pinned", name: "Pinned", glyph: "pin" },
    { id: "all", name: "Everything", glyph: "grid" },
    { id: "sudosoc", name: "SUDOSOC", glyph: "spark" },
    { id: "linux", name: "Linux", glyph: "terminal" },
    { id: "windows", name: "Windows", glyph: "windows" },
    { id: "android", name: "Android", glyph: "android" },
    { id: "settings", name: "Settings", glyph: "gear" }
];

function read(text) {
    let s = {};
    try { s = JSON.parse(text || "{}") } catch (e) { }
    return { own: s.own || [], edit: s.edit || {}, order: s.order || {} };
}

// {nodes: {id: node}, kids: {up: [id, ...]}}
function build(st, data) {
    const nodes = {}, kids = { "": [] };
    const put = n => {
        const e = st.edit[n.id] || {};
        nodes[n.id] = { id: n.id, up: n.up, kind: n.kind, own: !!n.own, tools: n.tools || [], name: e.name || n.name, glyph: e.glyph || n.glyph,
                        first: n.name, add: e.add || [], hide: e.hide || [], changed: !!st.edit[n.id] };
        (kids[n.up] = kids[n.up] || []).push(n.id);
    };
    for (const b of BASE) put({ id: b.id, up: "", kind: b.id === "sudosoc" ? "tools" : b.id, name: b.name, glyph: b.glyph });
    for (const d of (data.tabs || [])) {
        put({ id: d.id, up: "sudosoc", kind: "tools", name: d.name, glyph: d.icon });
        for (const s of d.tabs) put({ id: s.id, up: d.id, kind: "tools", name: s.name, glyph: s.icon, tools: s.tools });
    }
    for (const o of st.own) if (o.up === "" || nodes[o.up] || st.own.some(x => x.id === o.up))
        put({ id: o.id, up: o.up, kind: "own", own: true, name: o.name, glyph: o.glyph });
    for (const up in kids) {
        const want = st.order[up] || [];
        // One that is new since he arranged them keeps the place we gave it.
        const at = id => { const i = want.indexOf(id); return i < 0 ? kids[up].indexOf(id) - .5 : i };
        kids[up] = kids[up].slice().sort((a, b) => at(a) - at(b));
    }
    return { nodes: nodes, kids: kids };
}

function under(t, id) {
    let l = [];
    for (const k of (t.kids[id] || [])) l = l.concat([k], under(t, k));
    return l;
}

function path(t, id) {
    const l = [];
    for (let n = t.nodes[id]; n; n = t.nodes[n.up]) l.unshift(n);
    return l;
}

// The rows of the left column: a tab's own tabs show while it is open.
function rows(t, open, off, all) {
    const l = [];
    const walk = (up, deep) => {
        for (const id of (t.kids[up] || [])) {
            if (!all && off.includes(id)) continue;
            const has = (t.kids[id] || []).length > 0;
            l.push({ id: id, deep: deep, has: has, open: has && open.includes(id) });
            if (has && open.includes(id)) walk(id, deep + 1);
        }
    };
    walk("", 0);
    return l;
}
