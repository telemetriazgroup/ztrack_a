/* Driscoll dashboard — consume /TermoKing/driscoll* APIs */

const API_BASE = "/TermoKing";

const ETIQUETAS = [
  "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
  "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4",
  "P_Humedad", "V_Voltaje", "T_Setpoint", "T_PowerState",
];

const ETIQUETA_LABELS = {
  T_Suministro: "Temp. Suministro (°C)",
  T_Retorno: "Temp. Retorno (°C)",
  T_Evaporador: "Temp. Evaporador (°C)",
  T_Condensador: "Temp. Condensador (°C)",
  T_Compresor: "Temp. Compresor (°C)",
  T_Ambiente: "Temp. Ambiente (°C)",
  T_Usda1: "USDA 1 (°C)",
  T_Usda2: "USDA 2 (°C)",
  T_Usda3: "USDA 3 (°C)",
  T_Usda4: "USDA 4 (°C)",
  P_Humedad: "Humedad (%)",
  V_Voltaje: "Voltaje (V)",
  T_Setpoint: "Setpoint (°C)",
  T_PowerState: "Sombrear encendido (1)",
};

const DISPOSITIVOS = [
  "TUNEL111", "TUNEL222", "TUNEL333", "TUNEL444", "TUNEL555",
  "AREA111", "AREA222", "AREA333",
];

const DEFAULT_TAGS = new Set([
  "T_Suministro", "T_Retorno", "T_Setpoint", "T_PowerState",
]);

const TEMP_CAMPOS = new Set([
  "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
  "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4",
]);
const TEMP_MIN = -40;
const TEMP_MAX = 130;

const CHART_COLORS = [
  "#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#a855f7",
  "#06b6d4", "#ec4899", "#84cc16", "#f97316", "#6366f1",
  "#14b8a6", "#eab308", "#8b5cf6", "#64748b",
];

const POWER_SHADE_COLOR = "rgba(34, 197, 94, 0.18)";

const powerShadePlugin = {
  id: "powerShade",
  beforeDatasetsDraw(chart, _args, opts) {
    const { ctx, chartArea, scales } = chart;
    const intervals = opts?.intervals || [];
    if (!chartArea || !intervals.length || !scales?.x) return;

    ctx.save();
    ctx.fillStyle = opts.color || POWER_SHADE_COLOR;
    intervals.forEach(({ start, end }) => {
      const x1 = scales.x.getPixelForValue(start);
      const x2 = scales.x.getPixelForValue(end);
      const left = Math.min(x1, x2);
      const width = Math.abs(x2 - x1) || 2;
      ctx.fillRect(left, chartArea.top, width, chartArea.bottom - chartArea.top);
    });
    ctx.restore();
  },
};

function buildPowerIntervals(labels, powerSeries) {
  const intervals = [];
  let startIdx = null;

  for (let i = 0; i < powerSeries.length; i += 1) {
    const val = powerSeries[i];
    const isOn = val !== null && val !== undefined && Number(val) === 1;

    if (isOn && startIdx === null) {
      startIdx = i;
    } else if (!isOn && startIdx !== null) {
      intervals.push({ start: labels[startIdx], end: labels[i] });
      startIdx = null;
    }
  }

  if (startIdx !== null) {
    intervals.push({ start: labels[startIdx], end: labels[labels.length - 1] });
  }

  return intervals;
}

const state = {
  dispositivo: null,
  datos: [],
  grafica: null,
  live: {},
  chart: null,
  selectedTags: new Set(DEFAULT_TAGS),
};

function $(id) {
  return document.getElementById(id);
}

function pad(n) {
  return String(n).padStart(2, "0");
}

function toDatetimeLocalValue(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function fromDatetimeLocalValue(value) {
  if (!value) return null;
  return new Date(value);
}

function formatApiDate(date) {
  return `${pad(date.getDate())}-${pad(date.getMonth() + 1)}-${date.getFullYear()}_${pad(date.getHours())}-${pad(date.getMinutes())}-${pad(date.getSeconds())}`;
}

function formatDisplayDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString("es-CO", {
    day: "2-digit", month: "2-digit", year: "numeric",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
  });
}

function formatNumber(val, decimals = 1) {
  if (val === null || val === undefined || val === "") return "—";
  const n = Number(val);
  if (Number.isNaN(n)) return "—";
  return n.toFixed(decimals);
}

function sanitizeTempValue(val, field) {
  if (!TEMP_CAMPOS.has(field)) return val;
  if (val === null || val === undefined || val === "") return null;
  const n = Number(val);
  if (Number.isNaN(n) || n < TEMP_MIN || n > TEMP_MAX) return null;
  return n;
}

function sanitizeRow(row) {
  const out = { ...row };
  TEMP_CAMPOS.forEach((field) => {
    if (field in out) out[field] = sanitizeTempValue(out[field], field);
  });
  return out;
}

function sanitizeGrafica(grafica) {
  if (!grafica?.series) return grafica;
  const series = {};
  Object.entries(grafica.series).forEach(([field, values]) => {
    series[field] = values.map((v) => sanitizeTempValue(v, field));
  });
  return { ...grafica, series };
}

function powerLabel(val) {
  if (val === null || val === undefined || val === "") return { text: "Sin dato", cls: "power-unknown" };
  const n = Number(val);
  if (n === 1) return { text: "Encendido", cls: "power-on" };
  if (n === 0) return { text: "Apagado", cls: "power-off" };
  return { text: String(val), cls: "power-unknown" };
}

function deviceType(name) {
  return name.startsWith("TUNEL") ? "tunel" : "area";
}

function showToast(msg, isError = false) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.toggle("error", isError);
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 4000);
}

async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

function setRange12h() {
  const fin = new Date();
  const inicio = new Date(fin.getTime() - 12 * 60 * 60 * 1000);
  $("fecha-inicio").value = toDatetimeLocalValue(inicio);
  $("fecha-fin").value = toDatetimeLocalValue(fin);
}

function buildDeviceList() {
  const list = $("device-list");
  list.innerHTML = "";
  DISPOSITIVOS.forEach((name) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "device-btn";
    btn.dataset.device = name;
    if (!state.live[name]) btn.classList.add("no-data");
    if (state.dispositivo === name) btn.classList.add("active");

    const type = deviceType(name);
    btn.innerHTML = `
      <span>${name}</span>
      <span class="type-badge ${type}">${type === "tunel" ? "Túnel" : "Área"}</span>
    `;
    btn.addEventListener("click", () => selectDevice(name));
    list.appendChild(btn);
  });
}

function buildTagCheckboxes() {
  const container = $("tag-checkboxes");
  container.innerHTML = "";
  ETIQUETAS.forEach((tag) => {
    const label = document.createElement("label");
    label.className = "tag-item";
    const checked = state.selectedTags.has(tag);
    label.innerHTML = `
      <input type="checkbox" data-tag="${tag}" ${checked ? "checked" : ""} />
      <span>${ETIQUETA_LABELS[tag] || tag}</span>
    `;
    label.querySelector("input").addEventListener("change", (e) => {
      if (e.target.checked) state.selectedTags.add(tag);
      else state.selectedTags.delete(tag);
      renderChart();
    });
    container.appendChild(label);
  });
}

function renderLiveCards(data) {
  const grid = $("live-cards");
  const dispositivos = data.dispositivos || {};
  const sinDato = new Set(data.sin_dato || []);
  state.live = {};
  Object.entries(dispositivos).forEach(([name, doc]) => {
    state.live[name] = sanitizeRow(doc);
  });

  grid.innerHTML = "";
  DISPOSITIVOS.forEach((name) => {
    const doc = state.live[name];
    const card = document.createElement("div");
    card.className = "live-card";
    card.dataset.device = name;
    if (state.dispositivo === name) card.classList.add("active");

    if (!doc || sinDato.has(name)) {
      card.classList.add("empty");
      card.innerHTML = `
        <div class="live-card-header">
          <h3>${name}</h3>
          <span class="power-badge power-unknown">Sin dato</span>
        </div>
        <p class="fecha-live">Sin lecturas en GENERAL_live</p>
      `;
    } else {
      const power = powerLabel(doc.T_PowerState);
      card.innerHTML = `
        <div class="live-card-header">
          <h3>${name}</h3>
          <span class="power-badge ${power.cls}">${power.text}</span>
        </div>
        <div class="live-metrics">
          <div><span>Suministro</span><br><strong>${formatNumber(doc.T_Suministro)} °C</strong></div>
          <div><span>Retorno</span><br><strong>${formatNumber(doc.T_Retorno)} °C</strong></div>
          <div><span>Setpoint</span><br><strong>${formatNumber(doc.T_Setpoint)} °C</strong></div>
          <div><span>Voltaje</span><br><strong>${formatNumber(doc.V_Voltaje, 0)} V</strong></div>
        </div>
        <p class="fecha-live">${formatDisplayDate(doc.fecha_trama || doc.fecha)}</p>
      `;
    }

    card.addEventListener("click", () => {
      if (!card.classList.contains("empty")) selectDevice(name);
      else selectDevice(name);
    });
    grid.appendChild(card);
  });

  $("live-summary").textContent = `${data.total ?? 0} con dato · ${(data.sin_dato || []).length} sin dato`;
  $("live-updated").textContent = `Actualizado: ${new Date().toLocaleTimeString("es-CO")}`;
  buildDeviceList();
}

async function loadLive() {
  try {
    const data = await apiGet("/driscoll_live/");
    renderLiveCards(data);
  } catch (err) {
    showToast(`Error cargando live: ${err.message}`, true);
  }
}

function renderTable(datos) {
  const thead = $("data-table").querySelector("thead");
  const tbody = $("data-table").querySelector("tbody");
  const emptyMsg = $("empty-msg");

  if (!datos.length) {
    thead.innerHTML = "";
    tbody.innerHTML = "";
    emptyMsg.classList.remove("hidden");
    return;
  }
  emptyMsg.classList.add("hidden");

  const cols = ["fecha_trama", ...ETIQUETAS];
  thead.innerHTML = `<tr>${cols.map((c) => {
    if (c === "fecha_trama") return "<th>Fecha trama</th>";
    if (c === "T_PowerState") return "<th>Estado</th>";
    return `<th>${ETIQUETA_LABELS[c] || c}</th>`;
  }).join("")}</tr>`;

  tbody.innerHTML = datos.map((row) => {
    const cells = cols.map((col) => {
      if (col === "fecha_trama") {
        return `<td>${formatDisplayDate(row.fecha_trama || row.fecha)}</td>`;
      }
      if (col === "T_PowerState") {
        const p = powerLabel(row.T_PowerState);
        return `<td><span class="power-badge ${p.cls}">${p.text}</span></td>`;
      }
      const val = sanitizeTempValue(row[col], col);
      if (val === null || val === undefined) return "<td>—</td>";
      if (["P_Humedad", "V_Voltaje"].includes(col)) {
        return `<td>${formatNumber(val, col === "V_Voltaje" ? 0 : 1)}</td>`;
      }
      return `<td>${formatNumber(val)}</td>`;
    });
    return `<tr>${cells.join("")}</tr>`;
  }).join("");
}

function renderChart() {
  const canvas = $("chart-canvas");
  if (state.chart) {
    state.chart.destroy();
    state.chart = null;
  }

  if (!state.grafica || !state.grafica.fechas?.length) return;

  const { fechas, series } = state.grafica;
  const labels = fechas.map((f) => new Date(f));
  const selected = [...state.selectedTags];
  if (!selected.length) return;

  const hasPower = selected.includes("T_PowerState");
  const tempTags = selected.filter((t) => t !== "T_PowerState");

  const datasets = [];
  let colorIdx = 0;

  tempTags.forEach((tag) => {
    datasets.push({
      label: ETIQUETA_LABELS[tag] || tag,
      data: series[tag].map((v, i) => {
        const y = sanitizeTempValue(v, tag);
        return { x: labels[i], y: y === null ? null : Number(y) };
      }),
      borderColor: CHART_COLORS[colorIdx % CHART_COLORS.length],
      backgroundColor: "transparent",
      borderWidth: 2,
      pointRadius: fechas.length > 200 ? 0 : 2,
      tension: 0.15,
      yAxisID: "y",
      spanGaps: true,
    });
    colorIdx += 1;
  });

  const powerIntervals = hasPower
    ? buildPowerIntervals(labels, series.T_PowerState || [])
    : [];

  state.chart = new Chart(canvas, {
    type: "line",
    data: { datasets },
    plugins: [powerShadePlugin],
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        powerShade: {
          intervals: powerIntervals,
          color: POWER_SHADE_COLOR,
        },
        legend: {
          position: "top",
          labels: {
            color: "#e8edf4",
            boxWidth: 12,
            generateLabels(chart) {
              const items = Chart.defaults.plugins.legend.labels.generateLabels(chart);
              if (hasPower) {
                items.push({
                  text: "Encendido (sombreado)",
                  fillStyle: POWER_SHADE_COLOR,
                  strokeStyle: "rgba(34, 197, 94, 0.5)",
                  lineWidth: 1,
                  hidden: false,
                  datasetIndex: -1,
                });
              }
              return items;
            },
          },
        },
        tooltip: {
          callbacks: {
            label(ctx) {
              const label = ctx.dataset.label || "";
              if (ctx.parsed.y === null) return `${label}: —`;
              return `${label}: ${ctx.parsed.y}`;
            },
            afterBody(tooltipItems) {
              if (!hasPower || !tooltipItems.length) return [];
              const idx = tooltipItems[0].dataIndex;
              const p = powerLabel(series.T_PowerState[idx]);
              return [`Estado: ${p.text}`];
            },
          },
        },
      },
      scales: {
        x: {
          type: "time",
          time: {
            tooltipFormat: "dd/MM/yyyy HH:mm:ss",
            displayFormats: { hour: "HH:mm", minute: "HH:mm", second: "HH:mm:ss" },
          },
          ticks: { color: "#8b9cb3", maxRotation: 0 },
          grid: { color: "rgba(45, 58, 79, 0.6)" },
        },
        y: {
          type: "linear",
          position: "left",
          title: { display: true, text: "Temperatura / Humedad / Voltaje", color: "#8b9cb3" },
          ticks: { color: "#8b9cb3" },
          grid: { color: "rgba(45, 58, 79, 0.6)" },
        },
      },
    },
  });
}

async function loadDeviceData(device, useFormDates = true) {
  let path = `/driscoll/${device}`;
  if (useFormDates) {
    const inicio = fromDatetimeLocalValue($("fecha-inicio").value);
    const fin = fromDatetimeLocalValue($("fecha-fin").value);
    if (inicio && fin) {
      path += `?fecha_inicio=${encodeURIComponent(formatApiDate(inicio))}&fecha_fin=${encodeURIComponent(formatApiDate(fin))}`;
    }
  }

  $("btn-buscar").disabled = true;
  $("detail-title").textContent = `Cargando ${device}…`;

  try {
    const data = await apiGet(path);
    if (!data.valido) {
      showToast(data.mensaje || "Consulta no válida", true);
      state.datos = [];
      state.grafica = null;
      renderTable([]);
      renderChart();
      $("btn-excel").disabled = true;
      return;
    }

    state.dispositivo = device;
    state.datos = (data.datos || []).map(sanitizeRow);
    state.grafica = sanitizeGrafica(data.grafica || null);

    $("detail-title").textContent = device;
    $("range-label").textContent = `${formatDisplayDate(data.fecha_inicio)} → ${formatDisplayDate(data.fecha_fin)}`;
    $("total-label").textContent = `${data.total} registros`;
    $("btn-excel").disabled = state.datos.length === 0;

    document.querySelectorAll(".device-btn, .live-card").forEach((el) => {
      el.classList.toggle("active", el.dataset.device === device);
    });

    renderTable(state.datos);
    renderChart();

    if (!state.datos.length) {
      showToast("Sin registros en el rango seleccionado.");
    }
  } catch (err) {
    showToast(`Error: ${err.message}`, true);
  } finally {
    $("btn-buscar").disabled = false;
  }
}

function selectDevice(name) {
  state.dispositivo = name;
  buildDeviceList();
  document.querySelectorAll(".live-card").forEach((el) => {
    el.classList.toggle("active", el.dataset.device === name);
  });
  loadDeviceData(name, true);
}

function exportExcel() {
  if (!state.datos.length || !state.dispositivo) return;

  const headers = [
    "Fecha trama", ...ETIQUETAS.map((t) => ETIQUETA_LABELS[t] || t),
    "Estado texto",
  ];

  const rows = state.datos.map((row) => {
    const power = powerLabel(row.T_PowerState);
    return [
      row.fecha_trama || row.fecha || "",
      ...ETIQUETAS.map((t) => {
        const val = sanitizeTempValue(row[t], t);
        return val ?? "";
      }),
      power.text,
    ];
  });

  const ws = XLSX.utils.aoa_to_sheet([headers, ...rows]);
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, state.dispositivo.slice(0, 31));

  const inicio = $("fecha-inicio").value?.slice(0, 10) || "rango";
  const fin = $("fecha-fin").value?.slice(0, 10) || "ahora";
  const filename = `driscoll_${state.dispositivo}_${inicio}_${fin}.xlsx`;
  XLSX.writeFile(wb, filename);
  showToast(`Excel descargado: ${filename}`);
}

function bindEvents() {
  $("btn-refresh-live").addEventListener("click", loadLive);
  $("btn-12h").addEventListener("click", () => {
    setRange12h();
    if (state.dispositivo) loadDeviceData(state.dispositivo, true);
  });
  $("btn-buscar").addEventListener("click", () => {
    if (!state.dispositivo) {
      showToast("Seleccione un dispositivo primero.", true);
      return;
    }
    loadDeviceData(state.dispositivo, true);
  });
  $("btn-excel").addEventListener("click", exportExcel);
  $("btn-tags-all").addEventListener("click", () => {
    state.selectedTags = new Set(ETIQUETAS);
    buildTagCheckboxes();
    renderChart();
  });
  $("btn-tags-none").addEventListener("click", () => {
    state.selectedTags.clear();
    buildTagCheckboxes();
    renderChart();
  });
}

async function init() {
  buildTagCheckboxes();
  buildDeviceList();
  setRange12h();
  bindEvents();
  await loadLive();
  selectDevice("TUNEL333");
}

init();
