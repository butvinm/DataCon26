/* =========================================================================
   ChemX Extraction — DataCon'26 report
   All numbers are read verbatim from the repo:
     - experiments/003-name-to-smiles/results.csv  (cocrystals, run 1 per-field F1)
     - experiments/004-nanozymes-agent/results.csv (nanozymes,  run 1 per-field F1)
     - experiments/006-seltox-agent/results.csv    (seltox,     run 1 per-field F1)
     - baseline per-field F1 from the experiment READMEs (ChemX single-agent,
       recomputed on the same subset)
     - headline Macro-F1 + spread from README.md / experiments/README.md
   ========================================================================= */

/* Set this to the public GitHub repo URL before publishing. */
const REPO_URL = "https://github.com/butvinm/DataCon26";

/* ---- headline overview (Macro-F1, 3-run mean ± spread) ---- */
const OVERVIEW = {
  labels: ["Co-crystals\n(9 papers · small molecules)", "Nanozymes\n(19 papers · nanomaterials)", "SelTox\n(11 papers · nanomaterials)"],
  ours:   [0.478, 0.560, 0.516],
  spread: [0.001, 0.035, 0.029],
  base:   [0.345, 0.254, 0.1787]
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
  ],
  seltox: [
    { field: "np",                             ours: 0.714, base: 0.510 },
    { field: "coating",                        ours: 0.366, base: 0.345 },
    { field: "bacteria",                       ours: 0.688, base: 0.521 },
    { field: "mdr",                            ours: 0.369, base: 0.296 },
    { field: "strain",                         ours: 0.580, base: 0.287 },
    { field: "np_synthesis",                   ours: 0.064, base: 0.000 },
    { field: "method",                         ours: 0.682, base: 0.485 },
    { field: "mic_np_µg_ml",                   ours: 0.553, base: 0.324 },
    { field: "concentration",                  ours: 0.682, base: 0.000 },
    { field: "zoi_np_mm",                      ours: 0.643, base: 0.050 },
    { field: "np_size_min_nm",                 ours: 0.390, base: 0.087 },
    { field: "np_size_max_nm",                 ours: 0.390, base: 0.049 },
    { field: "np_size_avg_nm",                 ours: 0.450, base: 0.242 },
    { field: "shape",                          ours: 0.634, base: 0.325 },
    { field: "time_set_hours",                 ours: 0.537, base: 0.000 },
    { field: "zeta_potential_mV",              ours: 0.559, base: 0.141 },
    { field: "solvent_for_extract",            ours: 0.253, base: 0.013 },
    { field: "temperature_for_extract_C",      ours: 0.366, base: 0.000 },
    { field: "duration_preparing_extract_min", ours: 0.286, base: 0.000 },
    { field: "precursor_of_np",                ours: 0.470, base: 0.284 },
    { field: "concentration_of_precursor_mM",  ours: 0.561, base: 0.045 },
    { field: "hydrodynamic_diameter_nm",       ours: 0.529, base: 0.106 },
    { field: "ph_during_synthesis",            ours: 0.623, base: 0.000 }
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
