const $ = (s) => document.querySelector(s);
function el(tag, text) {
  const x = document.createElement(tag);
  x.textContent = text;
  return x;
}
function button(label, click) {
  const x = el("button", label);
  x.onclick = click;
  return x;
}
let domain = "RELATIONSHIP",
  offset = 0,
  q = "",
  key = "",
  role,
  seq = 0;
async function api(path, opts) {
  const res = await fetch("/api/" + path, opts);
  if (res.status === 409)
    throw Error("Data berubah. Buka kembali rekaman sebelum menyimpan.");
  if (!res.ok) throw Error("Permintaan gagal (" + res.status + ")");
  return res.json();
}
window.onunhandledrejection = (e) =>
  ($("#error").textContent = e.reason.message);
async function browse() {
  $("#scope").textContent = domain || "Semua domain";
  $("#error").textContent = "";
  const id = ++seq;
  const data = await api(
    "search?" +
      new URLSearchParams({
        domain,
        offset,
        q,
        queue: Number($("#queue").checked),
      }),
  );
  if (id !== seq) return;
  $("#list").replaceChildren();
  if (!data.items.length)
    $("#list").textContent =
      "Tidak ada hasil. Coba ubah kata kunci atau pilih Semua.";
  for (const row of data.items) {
    const b = button(row.title, () => openRecord(row.key));
    b.dataset.key = row.key;
    b.classList.toggle("active", key === row.key);
    b.append(el("br", ""), el("small", row.domain + " / " + row.status));
    $("#list").append(b);
  }
  $("#prev").disabled = !offset;
  $("#next").disabled = !data.more;
  $("#page").textContent = "Halaman " + (1 + offset / 30);
  $("section").scrollTop = 0;
  if (data.items.length) await openRecord(data.items[0].key);
  else {
    key = "";
    $("#detail").replaceChildren();
    $("#review").hidden = true;
  }
}
async function openRecord(k) {
  key = k;
  $("#error").textContent = "";
  $("#review").hidden = true;
  const d = $("#detail");
  d.textContent = "Memuat…";
  const r = await api("record?" + new URLSearchParams({ key: k }));
  if (k !== key) return;
  document
    .querySelectorAll("#list button")
    .forEach((b) => b.classList.toggle("active", b.dataset.key === key));
  const link = el("a", "Buka sumber ↗" + (r.line ? " · baris " + r.line : ""));
  link.title = r.path;
  link.href =
    "https://github.com/moonwitnessxv-creator/rocksoul-labs/blob/main/" +
    r.path +
    (r.line ? "#L" + r.line : "");
  link.target = "_blank";
  link.rel = "noopener";
  d.replaceChildren(
    el("small", r.domain + " / " + r.status),
    el("h1", r.title),
    el("p", r.body.description || r.body.summary || r.key),
    link,
  );
  if (
    (r.domain === "TEXT" && q.trim()) ||
    (r.key.startsWith("LAW:CASE-") && role === "reviewer")
  ) {
    const output = el("pre", "");
    const url =
      r.domain === "TEXT"
        ? "text?q=" + encodeURIComponent(q)
        : "law?id=" + encodeURIComponent(r.key.slice(4));
    d.append(
      button("Kueri engine " + r.domain, async () => {
        output.textContent = "Memuat…";
        try {
          const result = await fetch("/api/engine/" + url);
          const payload = await result.json();
          output.textContent =
            payload.error || JSON.stringify(payload.result, null, 2);
        } catch {
          output.textContent = "Gagal mengambil hasil engine.";
        }
      }),
      output,
    );
  }
  if (r.analysis) {
    const panel = el("details", "");
    panel.append(
      el(
        "summary",
        r.domain === "PERSPECTIVE"
          ? "Analisis perspektif"
          : "Ringkasan Correlation",
      ),
      el("pre", JSON.stringify(r.analysis, null, 2)),
    );
    d.append(panel);
  }
  if (r.edges.length) d.append(network(r));
  d.append(el("h2", "Daftar hubungan · " + r.edges.length + " relasi"));
  for (const e of r.edges) {
    const block = el("div", "");
    block.className = "edge";
    function node(id, title) {
      const b = button(title || id + " · belum tersedia", () => openRecord(id));
      b.disabled = !title || id === key;
      return b;
    }
    block.append(
      node(e.src, e.fromTitle),
      el("span", e.label + " →"),
      node(e.dst, e.toTitle),
      el("small", e.status),
    );
    if (e.origin !== key)
      block.append(button("Buka bukti", () => openRecord(e.origin)));
    d.append(block);
  }
  const raw = el("details", "");
  raw.open = !r.edges.length;
  raw.append(
    el("summary", "Data sumber dan bukti"),
    el("pre", JSON.stringify(r.body, null, 2)),
  );
  d.append(raw);
  if (r.history.length && r.history[0].source_hash !== r.revision) {
    d.append(
      el(
        "p",
        "Periksa kembali sumber. Data berubah atau penilaian sebelumnya belum mencatat versi.",
      ),
    );
  }
  d.append(el("h2", "Riwayat peninjauan · " + r.history.length));
  for (const h of r.history)
    d.append(
      el("small", h.created + " UTC / " + h.actor + " / " + h.decision),
      el("p", h.note),
    );
  $("#review").dataset.revision = r.revision;
  $("#review").reset();
  $("#review").hidden = role !== "reviewer";
  $("article").scrollTop = 0;
}
$("#review").onsubmit = async (e) => {
  e.preventDefault();
  const id = key;
  await api("review", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Labs": "review" },
    body: JSON.stringify({
      key,
      revision: $("#review").dataset.revision,
      decision: $("select").value,
      note: $("textarea").value,
    }),
  });
  if (key === id) {
    if ($("#queue").checked) await browse();
    else await openRecord(id);
  }
};
$("#find").onsubmit = (e) => {
  e.preventDefault();
  q = $("input").value;
  offset = 0;
  browse();
};
$("#queue").onchange = () => {
  offset = 0;
  browse();
};
$("#next").onclick = () => {
  offset += 30;
  browse();
};
$("#prev").onclick = () => {
  offset = Math.max(0, offset - 30);
  browse();
};
async function init() {
  const data = await api("domains");
  role = data.role;
  $("#role").textContent = data.actor + " / " + role;
  for (const x of [
    { domain: "", total: data.counts.reduce((s, x) => s + x.total, 0) },
    ...data.counts,
  ]) {
    const b = button(x.domain || "SEMUA", () => {
      domain = x.domain;
      offset = 0;
      $("nav .active")?.classList.remove("active");
      b.classList.add("active");
      browse();
    });
    b.append(el("span", x.total.toLocaleString("id-ID")));
    b.classList.toggle("active", domain === x.domain);
    $("nav").append(b);
  }
  await browse();
}
init();

function network(record) {
  const panel = el("div", ""),
    caption = el("p", "Pilih titik untuk melihat keterangannya."),
    go = button("Buka rekaman", () => {});
  panel.className = "map";
  const svg = (tag, props) => {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(props)) n.setAttribute(k, v);
    return n;
  };
  const canvas = svg("svg", {
    viewBox: "0 0 600 380",
    "aria-label": "Peta relasi satu langkah",
  });
  const nodes = new Map([[record.key, record.title]]);
  const edges = record.edges.slice(0, 10);
  for (const e of edges) {
    nodes.set(e.src, e.fromTitle);
    nodes.set(e.dst, e.toTitle);
  }
  const coords = new Map();
  let i = 0;
  for (const [id, title] of nodes) {
    const angle = (i * 2 * Math.PI) / Math.max(1, nodes.size - 1);
    coords.set(
      id,
      id === record.key
        ? [300, 190]
        : [300 + 215 * Math.cos(angle), 184 + 140 * Math.sin(angle)],
    );
    if (id !== record.key) i++;
  }
  for (const e of edges) {
    const [x1, y1] = coords.get(e.src),
      [x2, y2] = coords.get(e.dst);
    canvas.append(
      svg("line", {
        x1,
        y1,
        x2,
        y2,
        stroke: e.fromTitle && e.toTitle ? "#867caf" : "#f9ac75",
        "stroke-dasharray": e.fromTitle && e.toTitle ? "none" : "6 5",
      }),
    );
  }
  for (const [id, title] of nodes) {
    const [x, y] = coords.get(id);
    const g = svg("g", {
      transform: "translate(" + x + " " + y + ")",
      tabindex: 0,
      role: "button",
      "aria-label": title || id,
    });
    const label = svg("text", {
      y: 33,
      "text-anchor": "middle",
      fill: "#eee",
      "font-size": 14,
    });
    label.textContent = id.split(":")[0];
    g.append(
      svg("circle", {
        r: 17,
        fill: !title ? "#f9ac75" : id === record.key ? "#c8fc63" : "#b6a8fc",
      }),
      label,
    );
    g.onclick = () => {
      canvas
        .querySelectorAll("circle")
        .forEach((n) => n.removeAttribute("stroke"));
      g.firstChild.setAttribute("stroke", "white");
      caption.textContent =
        title || id + " · referensi belum tersedia dalam katalog";
      go.hidden = !title || id === record.key;
      go.onclick = () => openRecord(id);
    };
    g.onkeydown = (e) => {
      if (["Enter", " "].includes(e.key)) {
        e.preventDefault();
        g.onclick();
      }
    };
    canvas.append(g);
  }
  go.hidden = true;
  panel.append(
    canvas,
    el(
      "small",
      "Ungu · tersedia / Jingga · referensi saja" +
        (record.edges.length > 10 ? " / 10 relasi pertama" : ""),
    ),
    caption,
    go,
  );
  return panel;
}
