/* =========================================================================
   ChemX Extraction — DataCon'26 report
   All numbers are read verbatim from the repo:
     - experiments/003-name-to-smiles/results.csv  (cocrystals, run 1 per-field F1)
     - experiments/004-nanozymes-agent/results.csv (nanozymes,  run 1 per-field F1)
     - baseline per-field F1 from the experiment READMEs (ChemX single-agent,
       recomputed on the same subset)
     - headline Macro-F1 + spread from README.md / experiments/README.md
   ========================================================================= */

/* Set this to the public GitHub repo URL before publishing. */
const REPO_URL = "https://github.com/butvinm/DataCon26";

/* ---- headline overview (Macro-F1, 3-run mean ± spread) ---- */
const OVERVIEW = {
  labels: ["Co-crystals\n(9 papers · small molecules)", "Nanozymes\n(19 papers · nanomaterials)"],
  ours:   [0.478, 0.560],
  spread: [0.001, 0.035],
  base:   [0.345, 0.254]
};

/* ---- per-field F1: ours (results.csv, run 1) vs baseline (README) ---- */
const FIELDS = {
  cocrystals: [
    { field: "name_cocrystal",        ours: 0.485, base: 0.726 },
    { field: "ratio_cocrystal",       ours: 0.545, base: 0.615 },
    { field: "name_drug",             ours: 0.545, base: 0.630 },
    { field: "SMILES_drug",           ours: 0.444, base: 0.000 },
    { field: "name_coformer",         ours: 0.616, base: 0.222 },
    { field: "SMILES_coformer",       ours: 0.616, base: 0.111 },
    { field: "photostability_change", ours: 0.098, base: 0.111 }
  ],
  nanozymes: [
    { field: "formula",       ours: 0.729, base: 0.459 },
    { field: "activity",      ours: 0.782, base: 0.569 },
    { field: "syngony",       ours: 0.677, base: 0.090 },
    { field: "length",        ours: 0.714, base: 0.416 },
    { field: "width",         ours: 0.729, base: 0.318 },
    { field: "depth",         ours: 0.729, base: 0.000 },
    { field: "surface",       ours: 0.677, base: 0.035 },
    { field: "km_value",      ours: 0.729, base: 0.438 },
    { field: "km_unit",       ours: 0.677, base: 0.423 },
    { field: "vmax_value",    ours: 0.395, base: 0.350 },
    { field: "vmax_unit",     ours: 0.289, base: 0.180 },
    { field: "reaction_type", ours: 0.782, base: 0.382 },
    { field: "c_min",         ours: 0.329, base: 0.183 },
    { field: "c_max",         ours: 0.276, base: 0.156 },
    { field: "c_const",       ours: 0.673, base: 0.199 },
    { field: "c_const_unit",  ours: 0.673, base: 0.216 },
    { field: "ccat_value",    ours: 0.579, base: 0.197 },
    { field: "ccat_unit",     ours: 0.158, base: 0.045 },
    { field: "ph",            ours: 0.742, base: 0.420 },
    { field: "temperature",   ours: 0.677, base: 0.000 }
  ]
};

const COL = {
  ours:   "#16a394",
  oursHi: "#0d4f4a",
  base:   "#9fb4af",
  ink:    "#3a4a46",
  grid:   "rgba(15,31,28,.08)"
};

/* ---- wire up repo links ---- */
document.querySelectorAll("#repo-link-nav, #repo-link-foot").forEach(a => { a.href = REPO_URL; });

/* ============================ error-bar plugin ============================ */
const errorBarPlugin = {
  id: "errorBars",
  afterDatasetsDraw(chart, _args, opts) {
    const spread = opts && opts.spread;
    if (!spread) return;
    const { ctx, scales } = chart;
    const meta = chart.getDatasetMeta(0); // "ours" dataset
    ctx.save();
    ctx.strokeStyle = "#072d2a";
    ctx.lineWidth = 1.5;
    meta.data.forEach((bar, i) => {
      const s = spread[i];
      if (!s) return;
      const x = bar.x;
      const yTop = scales.y.getPixelForValue(OVERVIEW.ours[i] + s);
      const yBot = scales.y.getPixelForValue(OVERVIEW.ours[i] - s);
      const w = 6;
      ctx.beginPath();
      ctx.moveTo(x, yTop); ctx.lineTo(x, yBot);
      ctx.moveTo(x - w, yTop); ctx.lineTo(x + w, yTop);
      ctx.moveTo(x - w, yBot); ctx.lineTo(x + w, yBot);
      ctx.stroke();
    });
    ctx.restore();
  }
};

/* ============================ overview chart ============================ */
new Chart(document.getElementById("overviewChart"), {
  type: "bar",
  data: {
    labels: OVERVIEW.labels.map(l => l.split("\n")),
    datasets: [
      { label: "Our agent", data: OVERVIEW.ours, backgroundColor: COL.ours, borderRadius: 6, categoryPercentage: 0.62, barPercentage: 0.9 },
      { label: "ChemX single-agent", data: OVERVIEW.base, backgroundColor: COL.base, borderRadius: 6, categoryPercentage: 0.62, barPercentage: 0.9 }
    ]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      errorBars: { spread: OVERVIEW.spread },
      tooltip: {
        callbacks: {
          label: (c) => {
            const base = ` ${c.dataset.label}: ${c.parsed.y.toFixed(3)}`;
            if (c.datasetIndex === 0) return base + ` ± ${OVERVIEW.spread[c.dataIndex]}`;
            return base;
          }
        }
      }
    },
    scales: {
      y: { beginAtZero: true, max: 0.7, grid: { color: COL.grid }, ticks: { color: COL.ink } },
      x: { grid: { display: false }, ticks: { color: COL.ink, font: { size: 11 } } }
    }
  },
  plugins: [errorBarPlugin]
});

/* ============================ per-field chart ============================ */
let fieldChart;
function renderFieldChart(domain) {
  const rows = [...FIELDS[domain]].sort((a, b) => (b.ours - b.base) - (a.ours - a.base));
  const labels = rows.map(r => r.field);
  const data = {
    labels,
    datasets: [
      { label: "Ours", data: rows.map(r => r.ours), backgroundColor: COL.ours, borderRadius: 4 },
      { label: "Baseline", data: rows.map(r => r.base), backgroundColor: COL.base, borderRadius: 4 }
    ]
  };
  const opts = {
    indexAxis: "y",
    responsive: true, maintainAspectRatio: false,
    plugins: {
      legend: { display: true, position: "top", labels: { color: COL.ink, boxWidth: 12, font: { size: 11 } } },
      tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${c.parsed.x.toFixed(3)}` } }
    },
    scales: {
      x: { beginAtZero: true, max: 1, grid: { color: COL.grid }, ticks: { color: COL.ink } },
      y: { grid: { display: false }, ticks: { color: COL.ink, font: { family: "JetBrains Mono, monospace", size: 10 } } }
    }
  };
  if (fieldChart) { fieldChart.data = data; fieldChart.options = opts; fieldChart.update(); }
  else fieldChart = new Chart(document.getElementById("fieldChart"), { type: "bar", data, options: opts });
}

/* ============================ per-field table ============================ */
let tableState = { domain: "cocrystals", key: "delta", dir: "desc" };

function renderTable() {
  const tbody = document.querySelector("#fieldTable tbody");
  const rows = FIELDS[tableState.domain].map(r => ({ ...r, delta: +(r.ours - r.base).toFixed(3) }));
  const { key, dir } = tableState;
  rows.sort((a, b) => {
    let av = a[key], bv = b[key];
    if (key === "field") return dir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
    return dir === "asc" ? av - bv : bv - av;
  });
  tbody.innerHTML = rows.map(r => {
    const cls = r.delta > 0 ? "delta-pos" : (r.delta < 0 ? "delta-neg" : "");
    const sign = r.delta > 0 ? "+" : "";
    return `<tr>
      <td>${r.field}</td>
      <td class="num">${r.ours.toFixed(3)}</td>
      <td class="num">${r.base.toFixed(3)}</td>
      <td class="num"><span class="delta-pill ${cls}">${sign}${r.delta.toFixed(3)}</span></td>
    </tr>`;
  }).join("");

  document.querySelectorAll("#fieldTable th.sortable").forEach(th => {
    th.classList.remove("sorted-asc", "sorted-desc");
    if (th.dataset.key === key) th.classList.add(dir === "asc" ? "sorted-asc" : "sorted-desc");
  });
}

document.querySelectorAll("#fieldTable th.sortable").forEach(th => {
  th.addEventListener("click", () => {
    const key = th.dataset.key;
    if (tableState.key === key) tableState.dir = tableState.dir === "asc" ? "desc" : "asc";
    else { tableState.key = key; tableState.dir = key === "field" ? "asc" : "desc"; }
    renderTable();
  });
});

/* ============================ domain toggle ============================ */
document.querySelectorAll(".dom-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".dom-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    const d = btn.dataset.domain;
    tableState.domain = d;
    renderFieldChart(d);
    renderTable();
  });
});

/* ============================ init ============================ */
renderFieldChart("cocrystals");
renderTable();
