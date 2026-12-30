// Copying the install command, looking at a picture up close, and the search.
for (const b of document.querySelectorAll(".copy")) b.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = "Copied"; }
  catch { b.textContent = "Select it by hand"; }
  setTimeout(() => { b.textContent = "Copy"; }, 2000);
});

// On a small screen the contents would push the text off it.
const box = document.querySelector(".contents");
if (box && matchMedia("(max-width: 860px)").matches) box.open = false;

const find = document.querySelector("#find"), found = document.querySelector("#found");
if (find) {
  let all;
  const load = async () => { all ??= fetch("/search.json").then(r => r.json()); return all; };
  find.form.addEventListener("submit", e => { e.preventDefault(); found.querySelector("a")?.click(); });
  find.addEventListener("focus", load, { once: true });
  find.addEventListener("input", async () => {
    const words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
    const list = await load();
    found.replaceChildren();
    found.hidden = !words.length;
    if (!words.length) return;
    const hits = list.map(([to, page, head, text]) => {
      const h = head.toLowerCase(), t = text.toLowerCase();
      if (!words.every(w => h.includes(w) || t.includes(w))) return null;
      return { to, page, head, text, n: words.filter(w => h.includes(w)).length };
    }).filter(Boolean).sort((a, b) => b.n - a.n).slice(0, 8);
    for (const x of hits) {
      const li = document.createElement("li"), a = document.createElement("a"), s = document.createElement("span");
      a.href = x.to; a.textContent = x.head; s.textContent = x.page;
      a.append(s); li.append(a); found.append(li);
    }
    if (!hits.length) { const li = document.createElement("li"); li.textContent = "Nothing found."; found.append(li); }
  });
}
