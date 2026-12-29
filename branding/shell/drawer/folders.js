.pragma library
// Which folder a program is in. It starts in the one for its kind, and stays
// where the user puts it after that.
//   own    [{id, name, glyph}]         folders he made
//   edit   {id: {name, glyph}}         ours, renamed
//   moved  {program: folder}           "" is loose, outside any folder
//   order  [folder, ...]
var KINDS = [
    { id: "internet", name: "Internet", glyph: "globe" },
    { id: "security", name: "Security", glyph: "shield" },
    { id: "dev", name: "Development", glyph: "code" },
    { id: "office", name: "Office", glyph: "office" },
    { id: "media", name: "Sound and video", glyph: "music" },
    { id: "graphics", name: "Pictures", glyph: "image" },
    { id: "games", name: "Games", glyph: "game" },
    { id: "windows", name: "Windows", glyph: "windows" },
    { id: "android", name: "Android", glyph: "android" },
    { id: "system", name: "System", glyph: "gear" },
    { id: "tools", name: "Tools", glyph: "box" }
];

function read(text) {
    let s = {};
    try { s = JSON.parse(text || "{}") } catch (e) { }
    return { own: s.own || [], edit: s.edit || {}, moved: s.moved || {}, order: s.order || [] };
}

function kind(a, kinds) {
    if (a.from !== "linux") return a.from;
    return kinds[a.id.replace(/^applications:/, "")] || "tools";
}

// {folders: [{id, name, glyph, own, apps}], loose: [app]}
function sort(st, programs, kinds) {
    const all = {}, list = [], loose = [];
    for (const f of KINDS) { const e = st.edit[f.id] || {}; list.push(all[f.id] = { id: f.id, name: e.name || f.name, glyph: e.glyph || f.glyph, own: false, apps: [] }) }
    for (const f of st.own) list.push(all[f.id] = { id: f.id, name: f.name, glyph: f.glyph, own: true, apps: [] });
    for (const a of programs) {
        const to = a.id in st.moved ? st.moved[a.id] : kind(a, kinds);
        if (all[to]) all[to].apps.push(a); else loose.push(a);
    }
    const at = f => { const i = st.order.indexOf(f.id); return i < 0 ? 100 + list.indexOf(f) : i };
    const out = list.slice().sort((a, b) => at(a) - at(b)).filter(f => f.apps.length > 0 || f.own);
    // A folder with one thing in it only costs a click.
    return { folders: out.filter(f => f.own || f.apps.length > 1), loose: loose.concat(...out.filter(f => !f.own && f.apps.length === 1).map(f => f.apps)) };
}
