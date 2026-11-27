/* PROYECTO DR dashboard */

const API_BASE = "/proyectodr/api";
const REPORT_JOBS_API = `${API_BASE}/reporte-masivo/jobs`;
const REPORT_ARCHIVES_API = `${API_BASE}/reporte-masivo/archivos`;
const REPORT_CHUNK_BYTES = 4 * 1024 * 1024;
const CONFIG_API = "/proyectodr/config";
const LAYOUT_API = "/proyectodr/layout";
const LOGIN_USER = "DRISCOLLS";
const LOGIN_PASS = "@DRISCOLLS";
const SUPER_USER = "DRISCOLLS_SUPER";
const SUPER_PASS = "@DRISCOLLS_SUPER";
const API_QUERY_OFFSET = -5; // API consulta fechas en GMT-5 (naive BD)
const DEFAULT_TZ_OFFSET = -7; // Zona horaria de visualización por defecto
const DEFAULT_TEMP_UNIT = "F";
const DEFAULT_LANG = "es";

const STORAGE_AUTH = "proyectodr_auth";
const STORAGE_SUPER = "proyectodr_super";

const DEFAULT_LAYOUT_ASSIGNMENTS = {
  pretunel: "PRETUNEL",
  "t-top-1": "TUNEL111",
  "t-top-2": "TUNEL222",
  "t-top-3": "TUNEL333",
  "t-top-4": "TUNEL444",
  "t-top-5": "TUNEL555",
  "t-bot-1": "TUNEL666",
  "t-bot-2": "TUNEL777",
  "t-bot-3": "TUNEL888",
  "t-bot-4": "TUNEL999",
  "t-bot-5": "TUNELAAA",
  "area-top": "AREA111",
  "area-bot": "AREA222",
  loading: "LOADING",
};

const DEFAULT_ZONE_LABELS = {
  pretunel: "Pre-túnel",
  tunnel: "Blast Chiller · Túneles",
  area: "Área de proceso · Ambiente único",
  loading: "Loading · Despacho",
};

const DEFAULT_PLAN_PROPORTIONS = {
  pretunel_col: 1.45,
  tunnel_col: 1.0,
  right_col: 0.9,
  pretunel_min_px: 160,
};

const SLOT_ZONE_MAP = {
  pretunel: "pretunel",
  "t-top-1": "tunnel", "t-top-2": "tunnel", "t-top-3": "tunnel", "t-top-4": "tunnel", "t-top-5": "tunnel",
  "t-bot-1": "tunnel", "t-bot-2": "tunnel", "t-bot-3": "tunnel", "t-bot-4": "tunnel", "t-bot-5": "tunnel",
  "area-top": "area",
  "area-bot": "area",
  loading: "loading",
};

const ZONE_KEYS = ["pretunel", "tunnel", "area", "loading"];

const ZONE_AVG_FIELDS = ["T_Suministro", "T_Retorno", "T_Evaporador", "T_Setpoint"];
const ZONE_BUCKET_MS = 60000;

const I18N = {
  es: {
    lang: "Idioma",
    loginTitle: "TUNEL ZTRACK",
    loginSubtitle: "Monitoreo Túnel Planta · DRISCOLL",
    user: "Usuario",
    password: "Contraseña",
    enter: "Ingresar",
    loginHint: "Acceso figurativo · datos telemetría GMT-5",
    loginYourTime: "Hora de su dispositivo",
    appTitle: "TUNEL ZTRACK — Túnel Planta",
    dataTzNote: "datos GMT-5",
    settings: "Configuración",
    displayZone: "Zona de visualización",
    configNote: "Los datos de telemetría están en GMT-5. El sistema los homologa a la zona configurada sin usar la hora de su dispositivo.",
    deviceZone: "Zona del dispositivo",
    deviceZoneHint: "Detectada al ingresar (solo referencia)",
    deviceTimeNow: "Hora local del dispositivo",
    dataStoredAs: "Datos almacenados en",
    saveConfig: "Guardar configuración",
    configSaved: "Configuración guardada.",
    configLoaded: "Configuración cargada.",
    configError: "No se pudo guardar la configuración",
    close: "Cerrar",
    savedAt: "Guardado",
    temp: "Temp.",
    zone: "Zona",
    refreshLive: "Actualizar live",
    logout: "Salir",
    devices: "Dispositivos",
    dateRange: "Rango de fechas",
    from: "Desde",
    to: "Hasta",
    last12h: "Últimas 12 h",
    search: "Buscar",
    chartTags: "Etiquetas a graficar",
    allTags: "Todas",
    noTags: "Ninguna",
    liveState: "Estado en vivo",
    selectDevice: "Seleccione un dispositivo",
    downloadExcel: "Descargar Excel",
    dataTable: "Tabla de datos",
    emptyRange: "Sin registros en el rango seleccionado.",
    noData: "Sin dato",
    on: "Encendido",
    off: "Apagado",
    supply: "Suministro",
    returnTemp: "Retorno",
    voltage: "Voltaje",
    noLive: "Sin lecturas en PROYECTO_DR_live",
    withData: "con dato",
    withoutData: "sin dato",
    updated: "Actualizado",
    frameDate: "Fecha trama",
    status: "Estado",
    statusText: "Estado texto",
    loading: "Cargando",
    records: "registros",
    powerShade: "Encendido (sombreado)",
    chartY: "Temperatura",
    humidity: "Humedad",
    selectFirst: "Seleccione un dispositivo primero.",
    excelDone: "Excel descargado.",
    errorLive: "Error cargando live",
    errorGeneric: "Error",
    invalidQuery: "Consulta no válida",
    typeTunnel: "Túnel",
    typeArea: "Área",
    typeLoading: "Loading",
    typePretunel: "Pre-túnel",
    tag_T_Suministro: "Temp. Suministro",
    tag_T_Retorno: "Temp. Retorno",
    tag_T_Evaporador: "Temp. Evaporador",
    tag_T_Condensador: "Temp. Condensador",
    tag_T_Compresor: "Temp. Compresor",
    tag_T_Ambiente: "Temp. Ambiente",
    tag_T_Usda1: "USDA 1",
    tag_T_Usda2: "USDA 2",
    tag_T_Usda3: "USDA 3",
    tag_T_Usda4: "USDA 4",
    tag_P_Humedad: "Humedad (%)",
    tag_V_Voltaje: "Voltaje (V)",
    tag_T_Setpoint: "Setpoint",
    tag_T_PowerState: "Sombrear encendido (1)",
    plantMap: "Plano de planta",
    legendReefer: "Máquina reefer",
    editLayout: "Editar plano",
    saveLayout: "Guardar plano",
    resetLayout: "Restaurar plano",
    layoutEditHint: "Arrastre un equipo a otra posición para reasignar",
    layoutSaved: "Plano guardado.",
    layoutReset: "Plano restaurado al diseño de fábrica.",
    layoutError: "No se pudo guardar el plano",
    layoutPlanUpload: "Imagen del plano (guardar en servidor)",
    layoutPlanClear: "Quitar imagen guardada",
    superUser: "Superusuario",
    zonePretunel: "Pre-túnel",
    zoneTunnel: "Túnel",
    zoneArea: "Área de proceso (ambiente único)",
    zoneLoading: "Despacho",
    zoneBlast: "BLAST CHILLER · 10 túneles",
    viewPlan: "Ver plano",
    viewPlanHint: "Referencia de la planta · contenedores 40 pies · proporciones configurables",
    sectorNames: "Nombres de sectores",
    sectorNamesHint: "Visible en el plano y en la barra de zonas. Guardar con «Guardar plano».",
    planProportions: "Proporciones del plano",
    propPretunel: "Ancho Pre-túnel",
    propPretunelMin: "Mínimo px Pre-túnel",
    propRight: "Ancho columna derecha",
    zoneSelected: "Zona seleccionada",
    avgAll: "Prom. general",
    avgOn: "Prom. encendidos",
    avgOff: "Prom. apagados",
    unitsOn: "encendidos",
    unitsOff: "apagados",
    allUnitsOff: "Todos apagados",
    clickMachine: "Clic en una máquina para ver gráfica de un equipo",
    zoneAvgNote: "Promedio de la zona (fecha y temperaturas)",
    zoneRecords: "puntos promedio",
    avgReturn: "Prom. retorno",
    avgEvaporator: "Prom. evaporador",
    avgSetpoint: "Prom. setpoint",
    selectZoneOrDevice: "Seleccione una zona o un dispositivo",
    massReport: "Reporte masivo",
    massReportTitle: "Reporte masivo de datos",
    massReportHint: "Seleccione equipos y meses. ZIP con carpeta por dispositivo y Excel por mes. Mismos filtros de rango que las gráficas.",
    massReportDevices: "Equipos",
    massReportMonths: "Meses",
    massReportLayout: "Referencia de zonas (view layout)",
    massReportLayoutHint: "Incluida en el ZIP (_LEEME). Suba una imagen opcional del plano si la tiene.",
    massReportPlanUpload: "Imagen opcional del plano (incluir en ZIP)",
    massReportUseSavedPlan: "Incluir también el plano guardado en el servidor",
    massReportDownload: "Generar y descargar ZIP",
    massReportGenerating: "Generando reporte…",
    massReportDone: "ZIP descargado.",
    massReportError: "No se pudo generar el reporte",
    massReportPickOne: "Seleccione al menos un equipo y un mes.",
    massReportRunning: "Reporte masivo en proceso",
    massReportCancel: "Cancelar reporte",
    massReportInProgress: "Ya hay un reporte en curso. Espere, cancélelo o descárguelo.",
    massReportCancelled: "Reporte cancelado.",
    reportsAvailable: "Reportes disponibles",
    reportsAvailableHint: "ZIP en el servidor. Puede seguir navegando mientras se genera uno nuevo.",
    reportsEmpty: "No hay reportes guardados.",
    reportsDownload: "Descargar ZIP",
    reportsSize: "Tamaño",
    massReportReady: "Reporte listo. Descárguelo en «Reportes disponibles».",
    massReportReused: "Ya existía este reporte. Descárguelo en «Reportes disponibles».",
    reportDownloading: "Descargando reporte…",
  },
  en: {
    lang: "Language",
    loginTitle: "TUNEL ZTRACK",
    loginSubtitle: "Plant Tunnel Monitoring · DRISCOLL",
    user: "Username",
    password: "Password",
    enter: "Sign in",
    loginHint: "Decorative access · telemetry data GMT-5",
    loginYourTime: "Your device time",
    appTitle: "TUNEL ZTRACK — Plant Tunnel",
    dataTzNote: "data GMT-5",
    settings: "Settings",
    displayZone: "Display timezone",
    configNote: "Telemetry data is stored in GMT-5. The system converts it to your configured zone without using your device clock.",
    deviceZone: "Device timezone",
    deviceZoneHint: "Detected at sign-in (reference only)",
    deviceTimeNow: "Device local time",
    dataStoredAs: "Data stored in",
    saveConfig: "Save settings",
    configSaved: "Settings saved.",
    configLoaded: "Settings loaded.",
    configError: "Could not save settings",
    close: "Close",
    savedAt: "Saved",
    temp: "Temp.",
    zone: "Zone",
    refreshLive: "Refresh live",
    logout: "Sign out",
    devices: "Devices",
    dateRange: "Date range",
    from: "From",
    to: "To",
    last12h: "Last 12 h",
    search: "Search",
    chartTags: "Chart labels",
    allTags: "All",
    noTags: "None",
    liveState: "Live status",
    selectDevice: "Select a device",
    downloadExcel: "Download Excel",
    dataTable: "Data table",
    emptyRange: "No records in the selected range.",
    noData: "No data",
    on: "On",
    off: "Off",
    supply: "Supply",
    returnTemp: "Return",
    voltage: "Voltage",
    noLive: "No readings in PROYECTO_DR_live",
    withData: "with data",
    withoutData: "no data",
    updated: "Updated",
    frameDate: "Frame date",
    status: "Status",
    statusText: "Status text",
    loading: "Loading",
    records: "records",
    powerShade: "On (shaded)",
    chartY: "Temperature",
    humidity: "Humidity",
    selectFirst: "Select a device first.",
    excelDone: "Excel downloaded.",
    errorLive: "Error loading live",
    errorGeneric: "Error",
    invalidQuery: "Invalid query",
    typeTunnel: "Tunnel",
    typeArea: "Area",
    typeLoading: "Loading",
    typePretunel: "Pre-tunnel",
    tag_T_Suministro: "Supply temp.",
    tag_T_Retorno: "Return temp.",
    tag_T_Evaporador: "Evaporator temp.",
    tag_T_Condensador: "Condenser temp.",
    tag_T_Compresor: "Compressor temp.",
    tag_T_Ambiente: "Ambient temp.",
    tag_T_Usda1: "USDA 1",
    tag_T_Usda2: "USDA 2",
    tag_T_Usda3: "USDA 3",
    tag_T_Usda4: "USDA 4",
    tag_P_Humedad: "Humidity (%)",
    tag_V_Voltaje: "Voltage (V)",
    tag_T_Setpoint: "Setpoint",
    tag_T_PowerState: "Shade when on (1)",
    plantMap: "Plant layout",
    legendReefer: "Reefer unit",
    editLayout: "Edit layout",
    saveLayout: "Save layout",
    resetLayout: "Reset layout",
    layoutEditHint: "Drag a unit to another slot to reassign",
    layoutSaved: "Layout saved.",
    layoutReset: "Layout restored to factory default.",
    layoutError: "Could not save layout",
    layoutPlanUpload: "Floor plan image (save on server)",
    layoutPlanClear: "Remove saved image",
    superUser: "Superuser",
    zonePretunel: "Pre-tunnel",
    zoneTunnel: "Tunnel",
    zoneArea: "Processing area (single environment)",
    zoneLoading: "Dispatch",
    zoneBlast: "BLAST CHILLER · 10 tunnels",
    viewPlan: "View layout",
    viewPlanHint: "Plant reference · 40 ft containers · configurable proportions",
    sectorNames: "Sector names",
    sectorNamesHint: "Shown on the map and zone bar. Save with «Save layout».",
    planProportions: "Layout proportions",
    propPretunel: "Pre-tunnel width",
    propPretunelMin: "Pre-tunnel min px",
    propRight: "Right column width",
    zoneSelected: "Zone selected",
    avgAll: "Overall avg",
    avgOn: "On avg",
    avgOff: "Off avg",
    unitsOn: "on",
    unitsOff: "off",
    allUnitsOff: "All off",
    clickMachine: "Click a unit to view single-unit chart",
    zoneAvgNote: "Zone average (time and temperatures)",
    zoneRecords: "average points",
    avgReturn: "Return avg",
    avgEvaporator: "Evaporator avg",
    avgSetpoint: "Setpoint avg",
    selectZoneOrDevice: "Select a zone or a device",
    massReport: "Bulk report",
    massReportTitle: "Bulk data report",
    massReportHint: "Pick devices and months. ZIP with one folder per device and Excel per month. Same range filters as charts.",
    massReportDevices: "Devices",
    massReportMonths: "Months",
    massReportLayout: "Zone reference (view layout)",
    massReportLayoutHint: "Included in the ZIP (_LEEME). Optionally upload a floor plan image.",
    massReportPlanUpload: "Optional floor plan image (include in ZIP)",
    massReportUseSavedPlan: "Also include the plan image saved on the server",
    massReportDownload: "Generate and download ZIP",
    massReportGenerating: "Generating report…",
    massReportDone: "ZIP downloaded.",
    massReportError: "Could not generate report",
    massReportPickOne: "Select at least one device and one month.",
    massReportRunning: "Bulk report in progress",
    massReportCancel: "Cancel report",
    massReportInProgress: "A report is already running. Wait, cancel it, or download it.",
    massReportCancelled: "Report cancelled.",
    reportsAvailable: "Available reports",
    reportsAvailableHint: "ZIP files on the server. You can keep browsing while a new one is built.",
    reportsEmpty: "No stored reports.",
    reportsDownload: "Download ZIP",
    reportsSize: "Size",
    massReportReady: "Report ready. Download it under «Available reports».",
    massReportReused: "This report already exists. Download it under «Available reports».",
    reportDownloading: "Downloading report…",
  },
};

const ETIQUETAS = [
  "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
  "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4",
  "P_Humedad", "V_Voltaje", "T_Setpoint", "T_PowerState",
];

const TEMP_FIELDS = new Set([
  "T_Suministro", "T_Retorno", "T_Evaporador", "T_Condensador", "T_Compresor",
  "T_Ambiente", "T_Usda1", "T_Usda2", "T_Usda3", "T_Usda4", "T_Setpoint",
]);

const DISPOSITIVOS = [
  "TUNEL111", "TUNEL222", "TUNEL333", "TUNEL444", "TUNEL555",
  "TUNEL666", "TUNEL777", "TUNEL888", "TUNEL999", "TUNELAAA",
  "AREA111", "AREA222", "LOADING",
  "PRETUNEL",
];

const DEFAULT_TAGS = new Set([
  "T_Suministro", "T_Retorno", "T_Setpoint", "T_PowerState",
]);

const CAMPO_RANGOS = {
  T_Suministro: [-40, 50],
  T_Retorno: [-40, 50],
  T_Evaporador: [-40, 50],
  T_Condensador: [-20, 150],
  T_Compresor: [-20, 150],
  T_Ambiente: [-40, 50],
  T_Usda1: [-20, 40],
  T_Usda2: [-20, 40],
  T_Usda3: [-20, 40],
  T_Usda4: [-20, 40],
  P_Humedad: [0, 99],
  V_Voltaje: [0, 500],
  T_Setpoint: [-40, 50],
  T_PowerState: [0, 1],
};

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

const state = {
  dispositivo: null,
  datos: [],
  grafica: null,
  live: {},
  chart: null,
  selectedTags: new Set(DEFAULT_TAGS),
  tempUnit: DEFAULT_TEMP_UNIT,
  tzOffset: DEFAULT_TZ_OFFSET,
  lang: DEFAULT_LANG,
  deviceTzOffset: null,
  configUpdatedAt: null,
  configDirty: false,
  layoutSlots: [],
  layoutAssignments: { ...DEFAULT_LAYOUT_ASSIGNMENTS },
  layoutEdit: false,
  isSuper: false,
  dragSlotId: null,
  sinDato: new Set(),
  zoneLabels: { ...DEFAULT_ZONE_LABELS },
  planProportions: { ...DEFAULT_PLAN_PROPORTIONS },
  selectedZone: null,
  layoutHasPlanImage: false,
  reportPlanFile: null,
  reportJob: {
    id: null,
    pollTimer: null,
    running: false,
    downloading: false,
  },
};

function t(key) {
  return I18N[state.lang]?.[key] ?? I18N.es[key] ?? key;
}

function applyI18n() {
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (!key) return;
    if (key === "selectDevice" && state.dispositivo) return;
    el.textContent = t(key);
  });
  document.documentElement.lang = state.lang;
}

function $(id) {
  return document.getElementById(id);
}

function pad(n) {
  return String(n).padStart(2, "0");
}

function formatGmtLabel(offset) {
  if (offset === null || offset === undefined) return "—";
  if (offset === 0) return "GMT";
  return offset > 0 ? `GMT+${offset}` : `GMT${offset}`;
}

/** GMT del navegador/dispositivo (referencia; no altera datos GMT-5). */
function detectDeviceTzOffset() {
  return -new Date().getTimezoneOffset() / 60;
}

function formatDeviceNow(withSeconds = false) {
  const off = state.deviceTzOffset ?? detectDeviceTzOffset();
  const p = utcMsToWallParts(Date.now(), off);
  const hora = withSeconds
    ? `${pad(p.hh)}:${pad(p.mm)}:${pad(p.ss)}`
    : `${pad(p.hh)}:${pad(p.mm)}`;
  return `${pad(p.d)}/${pad(p.m)}/${p.y} ${hora} ${formatGmtLabel(off)}`;
}

let loginClockTimer = null;

function updateLoginDeviceClock() {
  state.deviceTzOffset = detectDeviceTzOffset();
  const el = $("login-device-datetime");
  if (el) el.textContent = formatDeviceNow(true);
}

function startLoginClock() {
  stopLoginClock();
  updateLoginDeviceClock();
  loginClockTimer = setInterval(updateLoginDeviceClock, 1000);
}

function stopLoginClock() {
  if (loginClockTimer) {
    clearInterval(loginClockTimer);
    loginClockTimer = null;
  }
}

/** Fecha ISO con Z/offset → instante UTC. Naive → reloj de pared GMT-5 (telemetría). */
function parseDataDateToUtcMs(iso) {
  if (!iso) return null;
  const texto = String(iso).trim();
  if (/[zZ]$/.test(texto) || /[+-]\d{2}:\d{2}$/.test(texto)) {
    const ms = new Date(texto).getTime();
    return Number.isNaN(ms) ? null : ms;
  }
  const normalizado = texto.includes("T") ? texto : texto.replace(" ", "T");
  const [datePart, timePart = "00:00:00"] = normalizado.split("T");
  const [y, m, d] = datePart.split("-").map(Number);
  if (!y || !m || !d) return null;
  const timeBits = timePart.replace("Z", "").split(":");
  const hh = Number(timeBits[0] || 0);
  const mm = Number(timeBits[1] || 0);
  const ss = Number(parseFloat(timeBits[2] || 0));
  // Reloj GMT-5 → UTC: restar offset (-5) = sumar 5 h
  return Date.UTC(y, m - 1, d, hh, mm, ss) - API_QUERY_OFFSET * 3600000;
}

function utcMsToWallParts(utcMs, offsetHours) {
  const wallMs = utcMs + offsetHours * 3600000;
  const d = new Date(wallMs);
  return {
    y: d.getUTCFullYear(),
    m: d.getUTCMonth() + 1,
    d: d.getUTCDate(),
    hh: d.getUTCHours(),
    mm: d.getUTCMinutes(),
    ss: d.getUTCSeconds(),
  };
}

function formatWallDateTime(parts, offsetHours) {
  return `${pad(parts.d)}/${pad(parts.m)}/${parts.y} ${pad(parts.hh)}:${pad(parts.mm)}:${pad(parts.ss)} ${formatGmtLabel(offsetHours)}`;
}

function formatDisplayDate(iso) {
  const utcMs = parseDataDateToUtcMs(iso);
  if (utcMs === null) return "—";
  const parts = utcMsToWallParts(utcMs, state.tzOffset);
  return formatWallDateTime(parts, state.tzOffset);
}

function utcMsToDatetimeLocalValue(ms) {
  const p = utcMsToWallParts(ms, state.tzOffset);
  return `${p.y}-${pad(p.m)}-${pad(p.d)}T${pad(p.hh)}:${pad(p.mm)}`;
}

function datetimeLocalValueToUtcMs(value) {
  if (!value) return null;
  const [datePart, timePart] = value.split("T");
  const [y, m, d] = datePart.split("-").map(Number);
  const [hh, mm] = timePart.split(":").map(Number);
  return Date.UTC(y, m - 1, d, hh, mm, 0) - state.tzOffset * 3600000;
}

function formatApiDateFromUtcMs(ms) {
  const p = utcMsToWallParts(ms, API_QUERY_OFFSET);
  return `${pad(p.d)}-${pad(p.m)}-${p.y}_${pad(p.hh)}-${pad(p.mm)}-${pad(p.ss)}`;
}

function dataDateToChartTime(iso) {
  const utcMs = parseDataDateToUtcMs(iso);
  if (utcMs === null) return new Date(iso);
  return new Date(utcMs + state.tzOffset * 3600000);
}

function tempUnitSymbol() {
  return state.tempUnit === "F" ? "°F" : "°C";
}

function celsiusToDisplay(c) {
  if (c === null || c === undefined || c === "") return null;
  const n = Number(c);
  if (Number.isNaN(n)) return null;
  if (state.tempUnit === "F") return (n * 9) / 5 + 32;
  return n;
}

function getEtiquetaLabel(field) {
  const base = t(`tag_${field}`) || field;
  if (TEMP_FIELDS.has(field)) return `${base} (${tempUnitSymbol()})`;
  return base;
}

function parseIsoToUtcMs(iso) {
  return parseDataDateToUtcMs(iso);
}

function formatNumber(val, decimals = 1) {
  if (val === null || val === undefined || val === "") return "—";
  const n = Number(val);
  if (Number.isNaN(n)) return "—";
  return n.toFixed(decimals);
}

function formatTempDisplay(celsiusVal, decimals = 1) {
  const v = celsiusToDisplay(celsiusVal);
  if (v === null) return "—";
  return formatNumber(v, decimals);
}

function sanitizeCampoValue(val, field) {
  const rango = CAMPO_RANGOS[field];
  if (!rango) return null;
  if (val === null || val === undefined || val === "") return null;
  const n = Number(val);
  if (Number.isNaN(n) || n < rango[0] || n > rango[1]) return null;
  return field === "T_PowerState" ? n : n;
}

function sanitizeRow(row) {
  const out = { ...row };
  ETIQUETAS.forEach((field) => {
    if (field in out) out[field] = sanitizeCampoValue(out[field], field);
  });
  return out;
}

function sanitizeGrafica(grafica) {
  if (!grafica?.series) return grafica;
  const series = {};
  Object.entries(grafica.series).forEach(([field, values]) => {
    series[field] = values.map((v) => sanitizeCampoValue(v, field));
  });
  return { ...grafica, series };
}

function buildPowerIntervals(labels, powerSeries) {
  const intervals = [];
  let startIdx = null;
  for (let i = 0; i < powerSeries.length; i += 1) {
    const val = powerSeries[i];
    const isOn = val !== null && val !== undefined && Number(val) === 1;
    if (isOn && startIdx === null) startIdx = i;
    else if (!isOn && startIdx !== null) {
      intervals.push({ start: labels[startIdx], end: labels[i] });
      startIdx = null;
    }
  }
  if (startIdx !== null) intervals.push({ start: labels[startIdx], end: labels[labels.length - 1] });
  return intervals;
}

function powerLabel(val) {
  if (val === null || val === undefined || val === "") return { text: t("noData"), cls: "power-unknown" };
  const n = Number(val);
  if (n === 1) return { text: t("on"), cls: "power-on" };
  if (n === 0) return { text: t("off"), cls: "power-off" };
  return { text: String(val), cls: "power-unknown" };
}

function powerLabelLive(val) {
  if (val === null || val === undefined || val === "") return { text: t("noData"), cls: "power-unknown" };
  const n = Number(val);
  if (n === 1) return { text: "ON", cls: "power-on" };
  if (n === 0) return { text: "OFF", cls: "power-off" };
  return { text: String(val), cls: "power-unknown" };
}

function deviceType(name) {
  if (name.startsWith("TUNEL")) return "tunel";
  if (name.startsWith("AREA")) return "area";
  if (name === "LOADING") return "loading";
  if (name === "PRETUNEL") return "pretunel";
  return "other";
}

function deviceTypeLabel(name) {
  const type = deviceType(name);
  if (type === "tunel") return t("typeTunnel");
  if (type === "area") return t("typeArea");
  if (type === "loading") return t("typeLoading");
  if (type === "pretunel") return t("typePretunel");
  return type;
}

function showToast(msg, isError = false) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.toggle("error", isError);
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 4000);
}

function updatePrefLabels() {
  const gmt = formatGmtLabel(state.tzOffset);
  const unit = tempUnitSymbol();
  $("tz-label").textContent = gmt;
  $("unit-label").textContent = unit;
  if ($("tz-label-side")) $("tz-label-side").textContent = gmt;
  if ($("device-tz-label")) $("device-tz-label").textContent = formatGmtLabel(state.deviceTzOffset);
  if ($("device-tz-label-modal")) $("device-tz-label-modal").textContent = formatGmtLabel(state.deviceTzOffset);
  if ($("device-time-now")) $("device-time-now").textContent = formatDeviceNow();
}

function parseMetaDateToUtcMs(iso) {
  if (!iso) return null;
  const t = String(iso).trim();
  if (/[zZ]$/.test(t) || /[+-]\d{2}:\d{2}$/.test(t)) {
    const ms = new Date(t).getTime();
    return Number.isNaN(ms) ? null : ms;
  }
  const ms = new Date(`${t}Z`).getTime();
  return Number.isNaN(ms) ? null : ms;
}

function buildTzSelectFor(selectId) {
  const sel = $(selectId);
  if (!sel) return;
  sel.innerHTML = "";
  for (let off = -12; off <= 14; off += 1) {
    const opt = document.createElement("option");
    opt.value = String(off);
    opt.textContent = formatGmtLabel(off);
    if (off === state.tzOffset) opt.selected = true;
    sel.appendChild(opt);
  }
}

function buildAllTzSelects() {
  ["tz-offset", "cfg-tz-offset", "modal-tz-offset", "report-tz-offset"].forEach(buildTzSelectFor);
}

function syncConfigControls() {
  const pairs = [
    ["temp-unit", state.tempUnit],
    ["cfg-temp-unit", state.tempUnit],
    ["modal-temp-unit", state.tempUnit],
    ["login-lang", state.lang],
    ["app-lang", state.lang],
    ["cfg-lang", state.lang],
    ["modal-lang", state.lang],
    ["tz-offset", String(state.tzOffset)],
    ["cfg-tz-offset", String(state.tzOffset)],
    ["modal-tz-offset", String(state.tzOffset)],
  ];
  pairs.forEach(([id, value]) => {
    const el = $(id);
    if (el) el.value = value;
  });
  updateConfigMeta();
}

function updateConfigMeta() {
  const meta = $("config-saved-at");
  if (!meta) return;
  if (!state.configUpdatedAt) {
    meta.classList.add("hidden");
    return;
  }
  const whenMs = parseMetaDateToUtcMs(state.configUpdatedAt);
  const when = whenMs === null ? "—" : formatWallDateTime(utcMsToWallParts(whenMs, state.tzOffset), state.tzOffset);
  meta.textContent = `${t("savedAt")}: ${when}`;
  meta.classList.remove("hidden");
}

async function configApiGet() {
  const res = await fetch(CONFIG_API);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

async function configApiPut(payload) {
  const res = await fetch(CONFIG_API, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

function applyPreferences(cfg, refreshData = false) {
  state.deviceTzOffset = cfg.device_tz_offset ?? state.deviceTzOffset ?? detectDeviceTzOffset();
  if (cfg.is_default && cfg.device_tz_offset == null) {
    state.tzOffset = state.deviceTzOffset;
  } else {
    state.tzOffset = Number(cfg.tz_offset ?? DEFAULT_TZ_OFFSET);
  }
  state.tempUnit = cfg.temp_unit === "C" ? "C" : "F";
  state.lang = cfg.lang === "en" ? "en" : "es";
  state.configUpdatedAt = cfg.updated_at || null;
  syncConfigControls();
  buildAllTzSelects();
  applyI18n();
  updatePrefLabels();
  buildTagCheckboxes();
  if (refreshData) {
    setRange12h();
    loadLive();
    if (state.dispositivo) loadDeviceData(state.dispositivo, true);
    else if (state.datos.length) {
      renderTable(state.datos);
      renderChart();
    }
  }
}

async function loadConfig() {
  try {
    const cfg = await configApiGet();
    applyPreferences(cfg, false);
    return cfg;
  } catch (_err) {
    applyPreferences({
      tz_offset: DEFAULT_TZ_OFFSET,
      temp_unit: DEFAULT_TEMP_UNIT,
      lang: DEFAULT_LANG,
    }, false);
    return null;
  }
}

async function saveConfig(showFeedback = true) {
  const payload = {
    tz_offset: state.tzOffset,
    temp_unit: state.tempUnit,
    lang: state.lang,
    device_tz_offset: state.deviceTzOffset,
  };
  try {
    const cfg = await configApiPut(payload);
    state.configDirty = false;
    state.configUpdatedAt = cfg.updated_at || new Date().toISOString();
    updateConfigMeta();
    if (showFeedback) showToast(t("configSaved"));
    return cfg;
  } catch (err) {
    if (showFeedback) showToast(`${t("configError")}: ${err.message}`, true);
    throw err;
  }
}

function readPrefsFromControls(source = "topbar") {
  if (source === "sidebar") {
    state.tzOffset = Number($("cfg-tz-offset").value);
    state.tempUnit = $("cfg-temp-unit").value;
    state.lang = $("cfg-lang").value;
  } else if (source === "modal") {
    state.tzOffset = Number($("modal-tz-offset").value);
    state.tempUnit = $("modal-temp-unit").value;
    state.lang = $("modal-lang").value;
  } else {
    state.tempUnit = $("temp-unit").value;
    state.tzOffset = Number($("tz-offset").value);
    state.lang = $("app-lang").value;
  }
  state.configDirty = true;
  syncConfigControls();
}

function onLangChangeFromControl(ev) {
  const id = ev?.target?.id || "app-lang";
  const source = id.startsWith("cfg-") ? "sidebar" : id.startsWith("modal-") ? "modal" : id === "login-lang" ? "login" : "topbar";
  if (source === "login") {
    state.lang = $("login-lang").value;
    syncConfigControls();
    applyI18n();
    return;
  }
  readPrefsFromControls(source);
  onLangChange(state.lang);
}

async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

function setRange12h() {
  const nowUtc = Date.now();
  const inicioUtc = nowUtc - 12 * 3600000;
  $("fecha-fin").value = utcMsToDatetimeLocalValue(nowUtc);
  $("fecha-inicio").value = utcMsToDatetimeLocalValue(inicioUtc);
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
      <span class="type-badge ${type}">${deviceTypeLabel(name)}</span>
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
      <span>${getEtiquetaLabel(tag)}</span>
    `;
    label.querySelector("input").addEventListener("change", (e) => {
      if (e.target.checked) state.selectedTags.add(tag);
      else state.selectedTags.delete(tag);
      renderChart();
    });
    container.appendChild(label);
  });
}

function getZoneLabel(zoneKey) {
  if (zoneKey === "label") return t("zoneBlast");
  return state.zoneLabels[zoneKey] || DEFAULT_ZONE_LABELS[zoneKey] || zoneKey;
}

function getZoneKeyForSlot(slotId) {
  return SLOT_ZONE_MAP[slotId] || null;
}

function getDevicesInZone(zoneKey) {
  return Object.entries(state.layoutAssignments)
    .filter(([slotId]) => SLOT_ZONE_MAP[slotId] === zoneKey)
    .map(([, dev]) => dev)
    .filter(Boolean);
}

function avgFieldFromDocs(docs, field, asDisplay = true) {
  const vals = docs
    .map((doc) => {
      const raw = sanitizeCampoValue(doc[field], field);
      if (raw === null) return null;
      return asDisplay && TEMP_FIELDS.has(field) ? celsiusToDisplay(raw) : Number(raw);
    })
    .filter((v) => v !== null && !Number.isNaN(v));
  if (!vals.length) return null;
  return vals.reduce((a, b) => a + b, 0) / vals.length;
}

function avgSupplyFromDocs(docs) {
  return avgFieldFromDocs(docs, "T_Suministro");
}

function fieldAvgsFromDocs(docs) {
  return {
    supply: avgFieldFromDocs(docs, "T_Suministro"),
    return: avgFieldFromDocs(docs, "T_Retorno"),
    evaporator: avgFieldFromDocs(docs, "T_Evaporador"),
    setpoint: avgFieldFromDocs(docs, "T_Setpoint"),
  };
}

function computeZoneStats(zoneKey) {
  const devices = getDevicesInZone(zoneKey);
  const docs = devices.map((id) => state.live[id]).filter(Boolean);
  const onDocs = docs.filter((d) => Number(sanitizeCampoValue(d.T_PowerState, "T_PowerState")) === 1);
  const offDocs = docs.filter((d) => Number(sanitizeCampoValue(d.T_PowerState, "T_PowerState")) === 0);
  const sym = tempUnitSymbol();
  const allTemps = fieldAvgsFromDocs(docs);
  const onTemps = fieldAvgsFromDocs(onDocs);
  const offTemps = fieldAvgsFromDocs(offDocs);
  return {
    zoneKey,
    total: devices.length,
    withData: docs.length,
    onCount: onDocs.length,
    offCount: offDocs.length,
    allAvg: allTemps.supply,
    onAvg: onTemps.supply,
    offAvg: offTemps.supply,
    allTemps,
    onTemps,
    offTemps,
    sym,
    allOff: docs.length > 0 && onDocs.length === 0,
    mixed: onDocs.length > 0 && offDocs.length > 0,
  };
}

function formatTempBlock(temps, sym) {
  const fmt = (v) => (v === null ? "—" : `${formatNumber(v, 1)}${sym}`);
  return `${t("supply")} ${fmt(temps.supply)} · ${t("returnTemp")} ${fmt(temps.return)} · ${t("tag_T_Evaporador")} ${fmt(temps.evaporator)} · ${t("tag_T_Setpoint")} ${fmt(temps.setpoint)}`;
}

function formatZoneStatsShort(stats) {
  if (!stats.withData) return t("noData");
  const sym = stats.sym;
  const fmt = (v) => (v === null ? "—" : `${formatNumber(v, 1)}${sym}`);
  if (stats.allOff) {
    return `${t("avgAll")} ${fmt(stats.allAvg)} · ${t("allUnitsOff")}`;
  }
  if (stats.mixed) {
    return `${t("avgOn")} ${fmt(stats.onAvg)} · ${t("avgOff")} ${fmt(stats.offAvg)}`;
  }
  if (stats.onCount > 0) {
    return `${t("avgOn")} ${fmt(stats.onAvg)} · ${stats.onCount} ${t("unitsOn")}`;
  }
  return `${t("avgAll")} ${fmt(stats.allAvg)}`;
}

function formatZoneStatsLong(stats) {
  if (!stats.withData) return `<p>${t("noLive")}</p>`;
  const sym = stats.sym;
  const blocks = [];
  if (stats.mixed) {
    if (stats.onCount > 0) {
      blocks.push(`<div><strong>${t("avgOn")} (${stats.onCount})</strong><br>${formatTempBlock(stats.onTemps, sym)}</div>`);
    }
    if (stats.offCount > 0) {
      blocks.push(`<div><strong>${t("avgOff")} (${stats.offCount})</strong><br>${formatTempBlock(stats.offTemps, sym)}</div>`);
    }
  } else if (stats.onCount > 0) {
    blocks.push(`<div><strong>${t("avgOn")} (${stats.onCount})</strong><br>${formatTempBlock(stats.onTemps, sym)}</div>`);
  } else {
    blocks.push(`<div><strong>${t("avgAll")}</strong><br>${formatTempBlock(stats.allTemps, sym)}</div>`);
  }
  return `<div class="zone-detail-metrics zone-detail-metrics-stack">${blocks.join("")}</div>`;
}

function avgNumeric(values) {
  const nums = values
    .map((v) => (v === null || v === undefined ? null : Number(v)))
    .filter((v) => v !== null && !Number.isNaN(v));
  if (!nums.length) return null;
  return nums.reduce((a, b) => a + b, 0) / nums.length;
}

function utcMsToDataIso(utcMs) {
  const p = utcMsToWallParts(utcMs, API_QUERY_OFFSET);
  return `${p.y}-${pad(p.m)}-${pad(p.d)}T${pad(p.hh)}:${pad(p.mm)}:${pad(p.ss)}`;
}

function bucketKeyFromRow(row) {
  const ms = parseDataDateToUtcMs(row.fecha_trama || row.fecha);
  if (ms === null) return null;
  return Math.floor(ms / ZONE_BUCKET_MS) * ZONE_BUCKET_MS;
}

function avgFechaIsoFromSamples(samples) {
  const msList = samples
    .map((s) => parseDataDateToUtcMs(s.fecha_trama || s.fecha))
    .filter((v) => v !== null);
  if (!msList.length) return null;
  const avgMs = msList.reduce((a, b) => a + b, 0) / msList.length;
  return utcMsToDataIso(avgMs);
}

function aggregateZoneHistorico(devicePayloads) {
  const buckets = new Map();
  devicePayloads.forEach((payload) => {
    (payload.datos || []).forEach((rawRow) => {
      const row = sanitizeRow(rawRow);
      const bk = bucketKeyFromRow(row);
      if (bk === null) return;
      if (!buckets.has(bk)) buckets.set(bk, { samples: [] });
      buckets.get(bk).samples.push(row);
    });
  });

  return [...buckets.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([, { samples }]) => {
      const row = {
        fecha_trama: avgFechaIsoFromSamples(samples),
        fecha: avgFechaIsoFromSamples(samples),
        zona_promedio: true,
        equipos_muestra: samples.length,
      };
      ZONE_AVG_FIELDS.forEach((field) => {
        row[field] = avgNumeric(samples.map((s) => sanitizeCampoValue(s[field], field)));
      });
      row.T_PowerState = avgNumeric(samples.map((s) => sanitizeCampoValue(s.T_PowerState, "T_PowerState")));
      row.V_Voltaje = avgNumeric(samples.map((s) => sanitizeCampoValue(s.V_Voltaje, "V_Voltaje")));
      return row;
    })
    .filter((row) => row.fecha_trama);
}

function buildGraficaFromDatos(datos) {
  const fechas = [];
  const series = {};
  ETIQUETAS.forEach((et) => { series[et] = []; });
  datos.forEach((row) => {
    fechas.push(row.fecha_trama || row.fecha || "");
    ETIQUETAS.forEach((et) => {
      series[et].push(row[et] ?? null);
    });
  });
  return { fechas, series, campos: [...ETIQUETAS], puntos: fechas.length };
}

function buildDateQuerySuffix(useFormDates) {
  if (!useFormDates) return "";
  const inicioMs = datetimeLocalValueToUtcMs($("fecha-inicio").value);
  const finMs = datetimeLocalValueToUtcMs($("fecha-fin").value);
  if (inicioMs === null || finMs === null) return "";
  return `?fecha_inicio=${encodeURIComponent(formatApiDateFromUtcMs(inicioMs))}&fecha_fin=${encodeURIComponent(formatApiDateFromUtcMs(finMs))}`;
}

function applyPlanProportions(root) {
  const el = root || $("floor-plan");
  if (!el) return;
  const p = state.planProportions;
  el.style.setProperty("--plan-pretunel-col", String(p.pretunel_col ?? 1.45));
  el.style.setProperty("--plan-tunnel-col", String(p.tunnel_col ?? 1));
  el.style.setProperty("--plan-right-col", String(p.right_col ?? 0.9));
  el.style.setProperty("--plan-pretunel-min", `${p.pretunel_min_px ?? 160}px`);
}

function syncProportionControls() {
  const p = state.planProportions;
  const map = [
    ["prop-pretunel-col", p.pretunel_col],
    ["prop-pretunel-min", p.pretunel_min_px],
    ["prop-right-col", p.right_col],
  ];
  map.forEach(([id, val]) => {
    const el = $(id);
    if (el) el.value = String(val);
  });
}

function buildSectorFields() {
  const wrap = $("sector-fields");
  if (!wrap) return;
  wrap.innerHTML = "";
  ZONE_KEYS.forEach((key) => {
    const fg = document.createElement("div");
    fg.className = "form-group";
    const label = document.createElement("label");
    label.setAttribute("for", `sector-${key}`);
    label.textContent = key;
    const input = document.createElement("input");
    input.type = "text";
    input.id = `sector-${key}`;
    input.maxLength = 80;
    input.value = getZoneLabel(key);
    input.addEventListener("input", (ev) => {
      state.zoneLabels[key] = ev.target.value;
      renderZoneBar();
      renderFloorPlan();
      renderZoneDetail();
    });
    fg.appendChild(label);
    fg.appendChild(input);
    wrap.appendChild(fg);
  });
}

function readSectorFields() {
  ZONE_KEYS.forEach((key) => {
    const el = $(`sector-${key}`);
    if (el?.value?.trim()) state.zoneLabels[key] = el.value.trim();
  });
}

function getDeviceForSlot(slotId) {
  return state.layoutAssignments[slotId] || null;
}

function getSlotForDevice(deviceId) {
  return Object.entries(state.layoutAssignments).find(([, dev]) => dev === deviceId)?.[0] || null;
}

function updateSuperUi() {
  const show = state.isSuper;
  ["btn-layout-edit", "btn-layout-save", "btn-layout-reset", "super-badge"].forEach((id) => {
    $(id)?.classList.toggle("hidden", !show);
  });
  $("sector-panel")?.classList.toggle("hidden", !show);
  if (!show) {
    state.layoutEdit = false;
    $("layout-hint")?.classList.add("hidden");
  }
  $("btn-layout-edit")?.classList.toggle("btn-primary", state.layoutEdit);
  if (show) buildSectorFields();
}

async function layoutApiGet() {
  const res = await fetch(LAYOUT_API);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

async function layoutApiPut(payload) {
  const res = await fetch(LAYOUT_API, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

async function loadLayout() {
  try {
    const layout = await layoutApiGet();
    state.layoutSlots = layout.slots || [];
    state.layoutAssignments = { ...DEFAULT_LAYOUT_ASSIGNMENTS, ...(layout.assignments || {}) };
    const loadedLabels = { ...(layout.zone_labels || {}) };
    if (!loadedLabels.area && (loadedLabels.area1 || loadedLabels.area2)) {
      loadedLabels.area = loadedLabels.area1 || loadedLabels.area2;
    }
    state.zoneLabels = { ...DEFAULT_ZONE_LABELS, ...loadedLabels };
    state.planProportions = { ...DEFAULT_PLAN_PROPORTIONS, ...(layout.plan_proportions || {}) };
    state.layoutHasPlanImage = Boolean(layout.has_plan_image);
  } catch (_err) {
    state.layoutSlots = [];
    state.layoutAssignments = { ...DEFAULT_LAYOUT_ASSIGNMENTS };
    state.zoneLabels = { ...DEFAULT_ZONE_LABELS };
    state.planProportions = { ...DEFAULT_PLAN_PROPORTIONS };
    state.layoutHasPlanImage = false;
  }
  syncProportionControls();
  applyPlanProportions();
  applyPlanProportions($("plan-modal-map"));
  renderZoneBar();
  renderFloorPlan();
}

function renderZoneBar() {
  const bar = $("zone-bar");
  if (!bar) return;
  bar.innerHTML = "";
  ZONE_KEYS.forEach((zoneKey) => {
    const stats = computeZoneStats(zoneKey);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "zone-chip";
    btn.dataset.zone = zoneKey;
    const devSlot = state.dispositivo ? getSlotForDevice(state.dispositivo) : null;
    const devZone = devSlot ? getZoneKeyForSlot(devSlot) : null;
    if (
      (state.selectedZone === zoneKey && !state.dispositivo)
      || devZone === zoneKey
    ) btn.classList.add("active");
    btn.innerHTML = `
      <span class="zone-chip-name">${getZoneLabel(zoneKey)}</span>
      <span class="zone-chip-stats">${formatZoneStatsShort(stats)}</span>
    `;
    btn.addEventListener("click", () => selectZone(zoneKey));
    bar.appendChild(btn);
  });
}

function renderZoneDetail() {
  const box = $("zone-detail");
  if (!box) return;
  if (!state.selectedZone || state.dispositivo) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }
  const stats = computeZoneStats(state.selectedZone);
  box.classList.remove("hidden");
  box.innerHTML = `
    <h3>${t("zoneSelected")}: ${getZoneLabel(state.selectedZone)}</h3>
    ${formatZoneStatsLong(stats)}
    <p class="meta-text">${t("zoneAvgNote")} · ${t("clickMachine")}</p>
  `;
}

function selectZone(zoneKey) {
  state.selectedZone = zoneKey;
  state.dispositivo = null;
  renderZoneBar();
  renderZoneDetail();
  renderFloorPlan();
  buildDeviceList();
  loadZoneData(zoneKey, true);
}

async function loadZoneData(zoneKey, useFormDates = true) {
  const devices = getDevicesInZone(zoneKey);
  const query = buildDateQuerySuffix(useFormDates);

  $("btn-buscar").disabled = true;
  $("detail-title").textContent = `${t("loading")} ${getZoneLabel(zoneKey)}…`;

  try {
    const payloads = await Promise.all(devices.map((d) => apiGet(`/${d}${query}`)));
    const valid = payloads.filter((p) => p && p.valido);
    if (!valid.length) {
      showToast(t("emptyRange"), true);
      state.datos = [];
      state.grafica = null;
      renderTable([]);
      renderChart();
      $("btn-excel").disabled = true;
      $("detail-title").textContent = `${getZoneLabel(zoneKey)} (${t("zoneSelected")})`;
      return;
    }

    const ref = valid[0];
    state.selectedZone = zoneKey;
    state.dispositivo = null;
    state.datos = aggregateZoneHistorico(valid);
    state.grafica = sanitizeGrafica(buildGraficaFromDatos(state.datos));

    $("detail-title").textContent = `${getZoneLabel(zoneKey)} (${t("zoneSelected")})`;
    $("range-label").textContent = `${formatDisplayDate(ref.fecha_inicio)} → ${formatDisplayDate(ref.fecha_fin)} · ${t("zoneAvgNote")}`;
    $("total-label").textContent = `${state.datos.length} ${t("zoneRecords")}`;
    $("btn-excel").disabled = state.datos.length === 0;

    document.querySelectorAll(".device-btn").forEach((el) => el.classList.remove("active"));
    document.querySelectorAll(".floor-slot").forEach((el) => {
      el.classList.remove("active");
      el.classList.toggle("zone-highlight", el.dataset.zone === zoneKey);
    });

    renderTable(state.datos);
    renderChart();
    renderZoneDetail();
    if (!state.datos.length) showToast(t("emptyRange"));
  } catch (err) {
    showToast(`${t("errorGeneric")}: ${err.message}`, true);
  } finally {
    $("btn-buscar").disabled = false;
  }
}

function reloadCurrentView(useFormDates = true) {
  if (state.dispositivo) {
    loadDeviceData(state.dispositivo, useFormDates);
  } else if (state.selectedZone) {
    loadZoneData(state.selectedZone, useFormDates);
  } else {
    showToast(t("selectZoneOrDevice"), true);
  }
}

function openPlanModal() {
  applyPlanProportions($("plan-modal-map"));
  renderPlanModalMap();
  $("plan-modal")?.classList.remove("hidden");
}

function closePlanModal() {
  $("plan-modal")?.classList.add("hidden");
}

function renderPlanReferenceMap(rootEl) {
  const root = rootEl || $("plan-modal-map");
  if (!root) return;
  root.innerHTML = "";
  applyPlanProportions(root);
  const slots = state.layoutSlots.length ? state.layoutSlots : [];
  slots.forEach((slot) => {
    if (slot.readonly || slot.zone === "label") {
      const el = document.createElement("div");
      el.className = "floor-slot zone-label";
      el.dataset.area = slot.area;
      el.innerHTML = `<span class="floor-slot-zone">${getZoneLabel("tunnel")}</span>`;
      root.appendChild(el);
      return;
    }
    const zoneKey = getZoneKeyForSlot(slot.id);
    const deviceId = getDeviceForSlot(slot.id);
    const el = document.createElement("div");
    el.className = `floor-slot zone-${zoneKey || "tunnel"}`;
    el.dataset.area = slot.area;
    el.innerHTML = `
      <div class="floor-slot-zone">${getZoneLabel(zoneKey)}</div>
      <h3 class="floor-slot-device">${deviceId || "—"}</h3>
      <span class="floor-reefer-icon"></span>
    `;
    root.appendChild(el);
  });
}

function renderPlanModalMap() {
  renderPlanReferenceMap($("plan-modal-map"));
}

function monthLabelFromKey(key) {
  const [y, m] = key.split("-").map(Number);
  const d = new Date(Date.UTC(y, m - 1, 1));
  const locale = state.lang === "en" ? "en-US" : "es-CO";
  const name = d.toLocaleString(locale, { month: "long", year: "numeric", timeZone: "UTC" });
  return `${name} (${key})`;
}

function buildReportMonthKeys(count = 24) {
  const keys = [];
  const now = new Date();
  let y = now.getUTCFullYear();
  let m = now.getUTCMonth() + 1;
  for (let i = 0; i < count; i += 1) {
    keys.push(`${y}-${pad(m)}`);
    m -= 1;
    if (m < 1) {
      m = 12;
      y -= 1;
    }
  }
  return keys;
}

function buildReportDeviceChecks() {
  const root = $("report-device-checks");
  if (!root) return;
  root.innerHTML = "";
  DISPOSITIVOS.forEach((dev) => {
    const label = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = dev;
    cb.checked = state.dispositivo === dev;
    cb.dataset.reportDevice = "1";
    label.appendChild(cb);
    label.appendChild(document.createTextNode(dev));
    root.appendChild(label);
  });
}

function buildReportMonthChecks() {
  const root = $("report-month-checks");
  if (!root) return;
  root.innerHTML = "";
  buildReportMonthKeys(30).forEach((key) => {
    const label = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = key;
    cb.dataset.reportMonth = "1";
    label.appendChild(cb);
    label.appendChild(document.createTextNode(monthLabelFromKey(key)));
    root.appendChild(label);
  });
}

function setReportChecks(selector, checked) {
  document.querySelectorAll(selector).forEach((el) => {
    el.checked = checked;
  });
}

function getReportSelectedDevices() {
  return [...document.querySelectorAll("[data-report-device]:checked")].map((el) => el.value);
}

function getReportSelectedMonths() {
  return [...document.querySelectorAll("[data-report-month]:checked")].map((el) => el.value);
}

function syncReportModalPrefs() {
  const tzEl = $("report-tz-offset");
  const tempEl = $("report-temp-unit");
  if (tzEl) tzEl.value = String(state.tzOffset);
  if (tempEl) tempEl.value = state.tempUnit;
  $("report-use-saved-wrap")?.classList.toggle("hidden", !state.layoutHasPlanImage);
}

function isReportJobBlocking() {
  return Boolean(state.reportJob.running);
}

function formatBytes(n) {
  const num = Number(n) || 0;
  if (num < 1024) return `${num} B`;
  if (num < 1024 * 1024) return `${(num / 1024).toFixed(1)} KB`;
  return `${(num / (1024 * 1024)).toFixed(2)} MB`;
}

function setReportFormDisabled(disabled) {
  $("report-form-body")?.classList.toggle("report-form-disabled", disabled);
  const dl = $("btn-report-download");
  if (dl) dl.disabled = disabled;
  $("btn-report-cancel")?.classList.toggle("hidden", !disabled);
  $("btn-mass-report")?.classList.toggle("report-busy", disabled);
}

function applyReportJobProgress(data) {
  const pct = Math.max(0, Math.min(100, Number(data?.progress) || 0));
  const msg = data?.message || t("massReportGenerating");
  const pctText = `${pct.toFixed(pct >= 100 ? 0 : 1)}%`;
  ["report-job-fill", "report-modal-fill"].forEach((id) => {
    const el = $(id);
    if (el) el.style.width = `${pct}%`;
  });
  ["report-job-percent", "report-modal-percent"].forEach((id) => {
    const el = $(id);
    if (el) el.textContent = pctText;
  });
  const msgEl = $("report-job-message");
  if (msgEl) msgEl.textContent = msg;
  const status = $("report-status");
  if (status) status.textContent = msg;
}

function showReportJobUi(show, running = false) {
  $("report-job-bar")?.classList.toggle("hidden", !show);
  document.body.classList.toggle("report-job-visible", show);
  $("report-progress-panel")?.classList.toggle("hidden", !running);
  $("btn-report-job-cancel")?.classList.toggle("hidden", !running);
  $("btn-report-job-reports")?.classList.toggle("hidden", running);
  setReportFormDisabled(running);
}

function clearReportJobUi() {
  stopReportJobPoll();
  state.reportJob.id = null;
  state.reportJob.downloading = false;
  state.reportJob.running = false;
  showReportJobUi(false);
  applyReportJobProgress({ progress: 0, message: "" });
}

function scrollToReportsPanel() {
  $("reports-panel")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function loadReportsList() {
  const root = $("reports-available-list");
  const empty = $("reports-empty");
  if (!root) return;
  try {
    const res = await fetch(REPORT_ARCHIVES_API);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const json = await res.json();
    const items = json.data || [];
    root.innerHTML = "";
    empty?.classList.toggle("hidden", items.length > 0);
    items.forEach((rep) => {
      const el = document.createElement("div");
      el.className = "report-item";
      const summary = rep.payload_summary || {};
      const devs = (summary.dispositivos || []).length;
      const meses = (summary.meses || []).length;
      const when = rep.ready_at || rep.created_at || "";
      el.innerHTML = `
        <div class="report-item-head">
          <strong>${rep.filename || rep.report_id}</strong>
          <span>${formatBytes(rep.size_bytes)}</span>
        </div>
        <div class="report-item-meta">${devs} equipos · ${meses} meses · ${when.slice(0, 16).replace("T", " ")}</div>
        <button type="button" class="btn btn-success btn-sm btn-report-dl" data-report-id="${rep.report_id}" data-filename="${rep.filename || "reporte.zip"}" data-size="${rep.size_bytes || 0}">${t("reportsDownload")}</button>
        <div class="report-dl-progress hidden"><div class="report-dl-progress-fill"></div></div>
      `;
      root.appendChild(el);
    });
    root.querySelectorAll(".btn-report-dl").forEach((btn) => {
      btn.addEventListener("click", () => {
        downloadStoredReport(
          btn.dataset.reportId,
          btn.dataset.filename,
          Number(btn.dataset.size) || 0,
          btn.closest(".report-item"),
        );
      });
    });
  } catch (_err) {
    empty?.classList.remove("hidden");
  }
}

async function downloadStoredReport(reportId, filenameHint, sizeHint, itemEl) {
  if (state.reportJob.downloading) {
    showToast(t("reportDownloading"), true);
    return;
  }
  state.reportJob.downloading = true;
  const progWrap = itemEl?.querySelector(".report-dl-progress");
  const progFill = itemEl?.querySelector(".report-dl-progress-fill");
  progWrap?.classList.remove("hidden");
  let offset = 0;
  let total = sizeHint || 0;
  const parts = [];
  try {
    while (true) {
      const url = `${REPORT_ARCHIVES_API}/${reportId}/descargar?offset=${offset}&limit=${REPORT_CHUNK_BYTES}`;
      const res = await fetch(url);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      if (!total) {
        total = parseInt(res.headers.get("X-Report-Total-Size") || "0", 10);
      }
      if (res.headers.get("Content-Type")?.includes("zip") && offset === 0) {
        const blob = await res.blob();
        triggerBlobDownload(blob, filenameHint);
        showToast(t("massReportDone"));
        return;
      }
      const buf = await res.arrayBuffer();
      if (!buf.byteLength) break;
      parts.push(buf);
      offset += buf.byteLength;
      if (progFill && total > 0) {
        progFill.style.width = `${Math.min(100, (offset / total) * 100)}%`;
      }
      if (total > 0 && offset >= total) break;
      if (!total && buf.byteLength < REPORT_CHUNK_BYTES) break;
    }
    if (parts.length) {
      const blob = new Blob(parts, { type: "application/zip" });
      triggerBlobDownload(blob, filenameHint);
      showToast(t("massReportDone"));
    }
  } catch (err) {
    showToast(`${t("massReportError")}: ${err.message}`, true);
  } finally {
    state.reportJob.downloading = false;
    progWrap?.classList.add("hidden");
    if (progFill) progFill.style.width = "0%";
  }
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename || "TUNEL_ZTRACK_reporte.zip";
  a.click();
  URL.revokeObjectURL(url);
}

async function handleReportJobComplete(data) {
  stopReportJobPoll();
  clearReportJobUi();
  await loadReportsList();
  showToast(data.reused ? t("massReportReused") : t("massReportReady"));
  scrollToReportsPanel();
}

function stopReportJobPoll() {
  if (state.reportJob.pollTimer) {
    clearInterval(state.reportJob.pollTimer);
    state.reportJob.pollTimer = null;
  }
}

async function pollReportJobOnce(jobId) {
  const res = await fetch(`${REPORT_JOBS_API}/${jobId}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  return json.data ?? json;
}

function startReportJobPoll(jobId, initialData = null) {
  stopReportJobPoll();
  state.reportJob.id = jobId;
  state.reportJob.running = true;
  showReportJobUi(true, true);
  if (initialData?.status === "done") {
    handleReportJobComplete(initialData);
    return;
  }
  const tick = async () => {
    try {
      const data = await pollReportJobOnce(jobId);
      applyReportJobProgress(data);
      if (data.status === "done") {
        await handleReportJobComplete(data);
        return;
      }
      if (data.status === "cancelled") {
        stopReportJobPoll();
        clearReportJobUi();
        showToast(t("massReportCancelled"));
        return;
      }
      if (data.status === "error") {
        stopReportJobPoll();
        clearReportJobUi();
        showToast(`${t("massReportError")}: ${data.error || data.message}`, true);
      }
    } catch (err) {
      stopReportJobPoll();
      clearReportJobUi();
      showToast(`${t("massReportError")}: ${err.message}`, true);
    }
  };
  tick();
  state.reportJob.pollTimer = setInterval(tick, 900);
}

async function cancelReportJob() {
  const jobId = state.reportJob.id;
  if (!jobId) return;
  try {
    const res = await fetch(`${REPORT_JOBS_API}/${jobId}/cancelar`, { method: "POST" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const json = await res.json();
    const st = json.data?.status;
    if (st === "done" || !state.reportJob.pollTimer) {
      stopReportJobPoll();
      clearReportJobUi();
      showToast(t("massReportCancelled"));
    } else {
      applyReportJobProgress({ message: t("massReportCancelled"), progress: json.data?.progress });
    }
  } catch (err) {
    showToast(`${t("massReportError")}: ${err.message}`, true);
  }
}

async function resumeActiveReportJobIfAny() {
  try {
    const res = await fetch(`${REPORT_JOBS_API}/activo`);
    if (!res.ok) return;
    const json = await res.json();
    const data = json.data;
    if (!data?.job_id) return;
    startReportJobPoll(data.job_id, data);
  } catch (_err) {
    /* ignore */
  }
}

function openReportModal() {
  if (isReportJobBlocking()) {
    $("report-modal")?.classList.remove("hidden");
    applyI18n();
    return;
  }
  buildReportDeviceChecks();
  buildReportMonthChecks();
  syncReportModalPrefs();
  buildTzSelectFor("report-tz-offset");
  const tzEl = $("report-tz-offset");
  if (tzEl) tzEl.value = String(state.tzOffset);
  renderPlanReferenceMap($("report-plan-map"));
  state.reportPlanFile = null;
  const fileEl = $("report-plan-file");
  if (fileEl) fileEl.value = "";
  showReportJobUi(false);
  $("report-modal")?.classList.remove("hidden");
  applyI18n();
}

function closeReportModal() {
  $("report-modal")?.classList.add("hidden");
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result;
      if (typeof dataUrl !== "string") {
        reject(new Error("invalid file"));
        return;
      }
      const comma = dataUrl.indexOf(",");
      const meta = dataUrl.slice(0, comma);
      const b64 = dataUrl.slice(comma + 1);
      const mime = meta.match(/:(.*?);/)?.[1] || "image/png";
      resolve({ mime, data_base64: b64 });
    };
    reader.onerror = () => reject(reader.error || new Error("read failed"));
    reader.readAsDataURL(file);
  });
}

async function runMassReport() {
  const devices = getReportSelectedDevices();
  const months = getReportSelectedMonths();
  if (!devices.length || !months.length) {
    showToast(t("massReportPickOne"), true);
    return;
  }
  const tz_offset = Number($("report-tz-offset")?.value ?? state.tzOffset);
  const temp_unit = $("report-temp-unit")?.value === "C" ? "C" : "F";
  const incluir_plano_guardado = Boolean($("report-use-saved-plan")?.checked);
  const payload = {
    dispositivos: devices,
    meses: months,
    tz_offset,
    temp_unit,
    lang: state.lang,
    incluir_plano_guardado,
  };
  const fileEl = $("report-plan-file");
  const file = fileEl?.files?.[0];
  if (file) {
    try {
      const img = await readFileAsBase64(file);
      payload.plan_image_base64 = img.data_base64;
      payload.plan_image_mime = img.mime;
      payload.incluir_plano_guardado = false;
    } catch (err) {
      showToast(`${t("massReportError")}: ${err.message}`, true);
      return;
    }
  }
  if (isReportJobBlocking()) {
    showToast(t("massReportInProgress"), true);
    return;
  }
  const btn = $("btn-report-download");
  if (btn) btn.disabled = true;
  try {
    const res = await fetch(REPORT_JOBS_API, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const errJson = await res.json();
        detail = errJson.detail || detail;
      } catch (_e) {
        /* ignore */
      }
      if (res.status === 409) {
        showToast(t("massReportInProgress"), true);
        await resumeActiveReportJobIfAny();
        return;
      }
      throw new Error(detail);
    }
    const json = await res.json();
    const data = json.data;
    const jobId = data?.job_id;
    if (!jobId) throw new Error("job_id missing");
    closeReportModal();
    startReportJobPoll(jobId, data);
  } catch (err) {
    showToast(`${t("massReportError")}: ${err.message}`, true);
    setReportFormDisabled(false);
  }
}

function swapLayoutAssignments(slotA, slotB) {
  if (!slotA || !slotB || slotA === slotB) return;
  const a = state.layoutAssignments[slotA];
  const b = state.layoutAssignments[slotB];
  if (!a || !b) return;
  state.layoutAssignments[slotA] = b;
  state.layoutAssignments[slotB] = a;
  renderFloorPlan();
}

function renderFloorPlanSlot(slot, sinDato) {
  if (slot.readonly || slot.zone === "label") {
    const el = document.createElement("div");
    el.className = "floor-slot zone-label";
    el.dataset.area = slot.area;
    el.innerHTML = `<span class="floor-slot-zone">${getZoneLabel("tunnel")}</span>`;
    return el;
  }

  const zoneKey = getZoneKeyForSlot(slot.id) || slot.zone || "tunnel";
  const deviceId = getDeviceForSlot(slot.id);
  const doc = deviceId ? state.live[deviceId] : null;
  const empty = !doc || sinDato.has(deviceId);
  const power = empty ? { cls: "power-unknown", text: t("noData") } : powerLabelLive(doc.T_PowerState);
  const sym = tempUnitSymbol();

  const el = document.createElement("div");
  el.className = `floor-slot zone-${zoneKey === "area" ? "area" : zoneKey}`;
  el.dataset.area = slot.area;
  el.dataset.slotId = slot.id;
  el.dataset.device = deviceId || "";
  el.dataset.zone = zoneKey;
  if (state.dispositivo === deviceId) el.classList.add("active");
  if (state.selectedZone === zoneKey && !state.dispositivo) el.classList.add("zone-highlight");
  if (empty) el.classList.add("state-empty");
  else if (power.cls === "power-on") el.classList.add("state-on");
  else if (power.cls === "power-off") el.classList.add("state-off");
  if (state.layoutEdit && state.isSuper) {
    el.classList.add("edit-mode");
    el.draggable = true;
  }

  const titleClass = !empty && power.cls === "power-on" ? "title-on" : !empty && power.cls === "power-off" ? "title-off" : "";
  el.innerHTML = `
    <div class="floor-slot-head">
      <div>
        <div class="floor-slot-zone">${getZoneLabel(zoneKey)}</div>
        <h3 class="floor-slot-device ${titleClass}">${deviceId || "—"}</h3>
      </div>
      <span class="floor-reefer-icon" title="${t("legendReefer")}"></span>
    </div>
    ${empty ? `<p class="floor-slot-time">${t("noLive")}</p>` : `
      <div class="floor-slot-metrics">
        <div><span>${t("supply")}</span><br><strong>${formatTempDisplay(doc.T_Suministro)} ${sym}</strong></div>
        <div><span>${t("returnTemp")}</span><br><strong>${formatTempDisplay(doc.T_Retorno)} ${sym}</strong></div>
        <div><span>${t("tag_T_Setpoint")}</span><br><strong>${formatTempDisplay(doc.T_Setpoint)} ${sym}</strong></div>
        <div><span>${t("voltage")}</span><br><strong>${formatNumber(doc.V_Voltaje, 0)} V</strong></div>
      </div>
      <p class="floor-slot-time">${formatDisplayDate(doc.fecha_trama || doc.fecha)} · <span class="power-badge ${power.cls}">${power.text}</span></p>
    `}`;

  if (!state.layoutEdit) {
    el.addEventListener("click", () => {
      if (deviceId) selectDevice(deviceId);
    });
  } else {
    el.addEventListener("dragstart", (ev) => {
      state.dragSlotId = slot.id;
      el.classList.add("dragging");
      ev.dataTransfer?.setData("text/plain", slot.id);
      ev.dataTransfer.effectAllowed = "move";
    });
    el.addEventListener("dragend", () => {
      state.dragSlotId = null;
      el.classList.remove("dragging");
      document.querySelectorAll(".floor-slot.drag-over").forEach((n) => n.classList.remove("drag-over"));
    });
    el.addEventListener("dragover", (ev) => {
      ev.preventDefault();
      el.classList.add("drag-over");
    });
    el.addEventListener("dragleave", () => el.classList.remove("drag-over"));
    el.addEventListener("drop", (ev) => {
      ev.preventDefault();
      el.classList.remove("drag-over");
      const from = ev.dataTransfer?.getData("text/plain") || state.dragSlotId;
      swapLayoutAssignments(from, slot.id);
    });
  }

  return el;
}

function renderFloorPlan() {
  const root = $("floor-plan");
  if (!root) return;
  applyPlanProportions(root);
  root.innerHTML = "";

  const slots = state.layoutSlots.length
    ? state.layoutSlots
    : Object.keys(DEFAULT_LAYOUT_ASSIGNMENTS).map((id) => ({
        id,
        area: id,
        zone: SLOT_ZONE_MAP[id] || "tunnel",
      }));

  const sinDato = state.sinDato.size
    ? state.sinDato
    : new Set(DISPOSITIVOS.filter((name) => !state.live[name]));

  slots.forEach((slot) => {
    root.appendChild(renderFloorPlanSlot(slot, sinDato));
  });

  if (!slots.some((s) => s.zone === "label")) {
    const band = document.createElement("div");
    band.className = "floor-slot zone-label";
    band.dataset.area = "tunnel-band";
    band.innerHTML = `<span class="floor-slot-zone">${getZoneLabel("tunnel")}</span>`;
    root.appendChild(band);
  }
  renderZoneBar();
}

function renderLiveCards(data) {
  const sinDato = new Set(data.sin_dato || []);
  state.sinDato = sinDato;
  state.live = {};
  Object.entries(data.dispositivos || {}).forEach(([name, doc]) => {
    state.live[name] = sanitizeRow(doc);
  });

  $("live-summary").textContent = `${data.total ?? 0} ${t("withData")} · ${(data.sin_dato || []).length} ${t("withoutData")}`;
  $("live-updated").textContent = `${t("updated")}: ${formatDisplayDate(new Date().toISOString())}`;
  renderFloorPlan();
  renderZoneDetail();
  buildDeviceList();
}

async function getLayoutPayload() {
  readSectorFields();
  const payload = {
    assignments: state.layoutAssignments,
    zone_labels: state.zoneLabels,
    plan_proportions: state.planProportions,
  };
  if ($("layout-plan-clear")?.checked) {
    payload.clear_plan_image = true;
  }
  const planFile = $("layout-plan-file")?.files?.[0];
  if (planFile) {
    const img = await readFileAsBase64(planFile);
    payload.plan_image = { mime: img.mime, data_base64: img.data_base64 };
  }
  return payload;
}

async function saveLayout(showFeedback = true) {
  try {
    const saved = await layoutApiPut(await getLayoutPayload());
    state.zoneLabels = { ...DEFAULT_ZONE_LABELS, ...(saved.zone_labels || {}) };
    state.planProportions = { ...DEFAULT_PLAN_PROPORTIONS, ...(saved.plan_proportions || {}) };
    state.layoutHasPlanImage = Boolean(saved.has_plan_image);
    syncProportionControls();
    $("layout-plan-file") && ($("layout-plan-file").value = "");
    $("layout-plan-clear") && ($("layout-plan-clear").checked = false);
    if (showFeedback) showToast(t("layoutSaved"));
    renderZoneBar();
    renderFloorPlan();
  } catch (err) {
    if (showFeedback) showToast(`${t("layoutError")}: ${err.message}`, true);
    throw err;
  }
}

function resetLayoutLocal() {
  state.layoutAssignments = { ...DEFAULT_LAYOUT_ASSIGNMENTS };
  state.zoneLabels = { ...DEFAULT_ZONE_LABELS };
  state.planProportions = { ...DEFAULT_PLAN_PROPORTIONS };
  syncProportionControls();
  buildSectorFields();
  applyPlanProportions();
  renderFloorPlan();
  renderZoneDetail();
  showToast(t("layoutReset"));
}

function onProportionChange() {
  state.planProportions = {
    pretunel_col: Number($("prop-pretunel-col")?.value || DEFAULT_PLAN_PROPORTIONS.pretunel_col),
    tunnel_col: DEFAULT_PLAN_PROPORTIONS.tunnel_col,
    right_col: Number($("prop-right-col")?.value || DEFAULT_PLAN_PROPORTIONS.right_col),
    pretunel_min_px: Number($("prop-pretunel-min")?.value || DEFAULT_PLAN_PROPORTIONS.pretunel_min_px),
  };
  applyPlanProportions();
  applyPlanProportions($("plan-modal-map"));
  renderFloorPlan();
}

async function resetLayout() {
  resetLayoutLocal();
  if (state.isSuper) {
    try {
      await saveLayout(false);
    } catch (_err) {
      /* toast en saveLayout */
    }
  }
}

function toggleLayoutEdit() {
  if (!state.isSuper) return;
  state.layoutEdit = !state.layoutEdit;
  $("layout-hint")?.classList.toggle("hidden", !state.layoutEdit);
  $("btn-layout-edit")?.classList.toggle("btn-primary", state.layoutEdit);
  renderFloorPlan();
}

async function loadLive() {
  try {
    const data = await apiGet("/live");
    renderLiveCards(data);
  } catch (err) {
    showToast(`${t("errorLive")}: ${err.message}`, true);
  }
}

function sortDatosDesc(datos) {
  return [...datos].sort((a, b) => {
    const msA = parseDataDateToUtcMs(a.fecha_trama || a.fecha) ?? 0;
    const msB = parseDataDateToUtcMs(b.fecha_trama || b.fecha) ?? 0;
    return msB - msA;
  });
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

  const sorted = sortDatosDesc(datos);

  const cols = ["fecha_trama", ...ETIQUETAS];
  thead.innerHTML = `<tr>${cols.map((c) => {
    if (c === "fecha_trama") return `<th>${t("frameDate")} (${formatGmtLabel(state.tzOffset)})</th>`;
    if (c === "T_PowerState") return `<th>${t("status")}</th>`;
    return `<th>${getEtiquetaLabel(c)}</th>`;
  }).join("")}</tr>`;

  tbody.innerHTML = sorted.map((row) => {
    const cells = cols.map((col) => {
      if (col === "fecha_trama") {
        return `<td>${formatDisplayDate(row.fecha_trama || row.fecha)}</td>`;
      }
      if (col === "T_PowerState") {
        const p = powerLabel(row.T_PowerState);
        return `<td><span class="power-badge ${p.cls}">${p.text}</span></td>`;
      }
      const val = sanitizeCampoValue(row[col], col);
      if (val === null || val === undefined) return "<td>—</td>";
      if (TEMP_FIELDS.has(col)) {
        return `<td>${formatTempDisplay(val)}</td>`;
      }
      if (col === "V_Voltaje") return `<td>${formatNumber(val, 0)}</td>`;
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
  if (!state.grafica?.fechas?.length) return;

  const { fechas, series } = state.grafica;
  const labels = fechas.map((f) => dataDateToChartTime(f));
  const selected = [...state.selectedTags];
  if (!selected.length) return;

  const hasPower = selected.includes("T_PowerState");
  const tempTags = selected.filter((t) => t !== "T_PowerState");
  const datasets = [];
  let colorIdx = 0;

  tempTags.forEach((tag) => {
    const isTemp = TEMP_FIELDS.has(tag);
    datasets.push({
      label: getEtiquetaLabel(tag),
      data: series[tag].map((v, i) => {
        const c = sanitizeCampoValue(v, tag);
        if (c === null) return { x: labels[i], y: null };
        const y = isTemp ? celsiusToDisplay(c) : Number(c);
        return { x: labels[i], y };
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

  const powerIntervals = hasPower ? buildPowerIntervals(labels, series.T_PowerState || []) : [];
  const sym = tempUnitSymbol();

  state.chart = new Chart(canvas, {
    type: "line",
    data: { datasets },
    plugins: [powerShadePlugin],
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        powerShade: { intervals: powerIntervals, color: POWER_SHADE_COLOR },
        legend: {
          position: "top",
          labels: {
            color: "#e8edf4",
            boxWidth: 12,
            generateLabels(chart) {
              const items = Chart.defaults.plugins.legend.labels.generateLabels(chart);
              if (hasPower) {
                items.push({
                  text: t("powerShade"),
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
            title(items) {
              if (!items.length) return "";
              const x = items[0].parsed.x;
              const d = new Date(x);
              return `${pad(d.getUTCDate())}/${pad(d.getUTCMonth() + 1)}/${d.getUTCFullYear()} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())} ${formatGmtLabel(state.tzOffset)}`;
            },
            label(ctx) {
              const label = ctx.dataset.label || "";
              if (ctx.parsed.y === null) return `${label}: —`;
              return `${label}: ${ctx.parsed.y}`;
            },
            afterBody(tooltipItems) {
              if (!hasPower || !tooltipItems.length) return [];
              const idx = tooltipItems[0].dataIndex;
              return [`${t("status")}: ${powerLabel(series.T_PowerState[idx]).text}`];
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
          title: { display: true, text: formatGmtLabel(state.tzOffset), color: "#8b9cb3" },
        },
        y: {
          type: "linear",
          position: "left",
          title: {
            display: true,
            text: `${t("chartY")} (${sym}) / ${t("humidity")} (%) / ${t("voltage")} (V)`,
            color: "#8b9cb3",
          },
          ticks: { color: "#8b9cb3" },
          grid: { color: "rgba(45, 58, 79, 0.6)" },
        },
      },
    },
  });
}

async function loadDeviceData(device, useFormDates = true) {
  const path = `/${device}${buildDateQuerySuffix(useFormDates)}`;

  $("btn-buscar").disabled = true;
  $("detail-title").textContent = `${t("loading")} ${device}…`;

  try {
    const data = await apiGet(path);
    if (!data.valido) {
      showToast(data.mensaje || t("invalidQuery"), true);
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
    $("total-label").textContent = `${data.total} ${t("records")}`;
    $("btn-excel").disabled = state.datos.length === 0;

    document.querySelectorAll(".device-btn, .floor-slot").forEach((el) => {
      el.classList.toggle("active", el.dataset.device === device);
    });

    renderTable(state.datos);
    renderChart();
    if (!state.datos.length) showToast(t("emptyRange"));
  } catch (err) {
    showToast(`${t("errorGeneric")}: ${err.message}`, true);
  } finally {
    $("btn-buscar").disabled = false;
  }
}

function selectDevice(name) {
  state.dispositivo = name;
  const slotId = getSlotForDevice(name);
  state.selectedZone = slotId ? getZoneKeyForSlot(slotId) : null;
  buildDeviceList();
  document.querySelectorAll(".floor-slot").forEach((el) => {
    el.classList.toggle("active", el.dataset.device === name);
    el.classList.toggle("zone-highlight", false);
  });
  renderZoneBar();
  renderZoneDetail();
  loadDeviceData(name, true);
}

function exportExcel() {
  if (!state.datos.length || (!state.dispositivo && !state.selectedZone)) return;
  const sym = tempUnitSymbol();
  const sheetLabel = state.dispositivo || getZoneLabel(state.selectedZone);
  const headers = [
    `${t("frameDate")} (${formatGmtLabel(state.tzOffset)})`,
    ...ETIQUETAS.map((tag) => getEtiquetaLabel(tag)),
    t("statusText"),
  ];

  const rows = sortDatosDesc(state.datos).map((row) => {
    const power = powerLabel(row.T_PowerState);
    return [
      formatDisplayDate(row.fecha_trama || row.fecha),
      ...ETIQUETAS.map((t) => {
        const val = sanitizeCampoValue(row[t], t);
        if (val === null) return "";
        if (TEMP_FIELDS.has(t)) return formatTempDisplay(val);
        return val;
      }),
      power.text,
    ];
  });

  const ws = XLSX.utils.aoa_to_sheet([headers, ...rows]);
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, sheetLabel.slice(0, 31).replace(/[^\w-]+/g, "_"));
  const inicio = $("fecha-inicio").value?.slice(0, 10) || "rango";
  const fin = $("fecha-fin").value?.slice(0, 10) || "ahora";
  XLSX.writeFile(wb, `proyecto_dr_${sheetLabel.replace(/[^\w-]+/g, "_")}_${sym}_${inicio}_${fin}.xlsx`);
  showToast(t("excelDone"));
}

function onLangChange(lang) {
  state.lang = lang;
  state.configDirty = true;
  syncConfigControls();
  applyI18n();
  buildTagCheckboxes();
  if (!$("app-shell").classList.contains("hidden")) {
    loadLive();
    if (state.datos.length) {
      renderTable(state.datos);
      renderChart();
    } else if (!state.dispositivo) {
      $("detail-title").textContent = t("selectDevice");
    }
  }
}

function onTempUnitChange(ev) {
  const id = ev?.target?.id || "temp-unit";
  const source = id.startsWith("cfg-") ? "sidebar" : id.startsWith("modal-") ? "modal" : "topbar";
  readPrefsFromControls(source);
  updatePrefLabels();
  buildTagCheckboxes();
  if (!$("app-shell").classList.contains("hidden")) {
    loadLive();
    if (state.datos.length) {
      renderTable(state.datos);
      renderChart();
    }
  }
}

function onTzChange(ev) {
  const id = ev?.target?.id || "tz-offset";
  const source = id.startsWith("cfg-") ? "sidebar" : id.startsWith("modal-") ? "modal" : "topbar";
  readPrefsFromControls(source);
  updatePrefLabels();
  if (!$("app-shell").classList.contains("hidden")) {
    setRange12h();
    if (state.dispositivo) loadDeviceData(state.dispositivo, true);
    else loadLive();
  }
}

async function persistConfig(source = "sidebar", refreshData = true) {
  readPrefsFromControls(source);
  try {
    await saveConfig(true);
    applyPreferences({
      tz_offset: state.tzOffset,
      temp_unit: state.tempUnit,
      lang: state.lang,
      updated_at: state.configUpdatedAt,
    }, refreshData);
  } catch (_err) {
    /* toast ya mostrado */
  }
}

function openConfigModal() {
  syncConfigControls();
  updatePrefLabels();
  applyI18n();
  $("config-modal").classList.remove("hidden");
}

function closeConfigModal() {
  $("config-modal").classList.add("hidden");
}

function showApp() {
  stopLoginClock();
  $("login-screen").classList.add("hidden");
  $("app-shell").classList.remove("hidden");
}

function showLogin() {
  $("login-screen").classList.remove("hidden");
  $("app-shell").classList.add("hidden");
  sessionStorage.removeItem(STORAGE_AUTH);
  sessionStorage.removeItem(STORAGE_SUPER);
  state.dispositivo = null;
  state.isSuper = false;
  state.layoutEdit = false;
  updateSuperUi();
  state.deviceTzOffset = detectDeviceTzOffset();
  $("login-user").value = "";
  $("login-pass").value = "";
  applyI18n();
  startLoginClock();
}

function handleLogin(e) {
  e.preventDefault();
  const user = ($("login-user").value || "").trim();
  const pass = $("login-pass").value || "";
  state.lang = $("login-lang").value;
  state.deviceTzOffset = detectDeviceTzOffset();
  state.isSuper = user === SUPER_USER && pass === SUPER_PASS;
  if (user !== LOGIN_USER && user !== SUPER_USER) {
    showToast(t("errorGeneric"), true);
    return;
  }
  if (user === LOGIN_USER && pass !== LOGIN_PASS) {
    showToast(t("errorGeneric"), true);
    return;
  }
  if (user === SUPER_USER && pass !== SUPER_PASS) {
    showToast(t("errorGeneric"), true);
    return;
  }
  sessionStorage.setItem(STORAGE_AUTH, "1");
  sessionStorage.setItem(STORAGE_SUPER, state.isSuper ? "1" : "0");
  showApp();
  bootDashboard();
}

function bindEvents() {
  $("login-form").addEventListener("submit", handleLogin);
  $("btn-logout").addEventListener("click", showLogin);
  $("login-lang").addEventListener("change", onLangChangeFromControl);
  $("app-lang").addEventListener("change", onLangChangeFromControl);
  $("cfg-lang").addEventListener("change", onLangChangeFromControl);
  $("modal-lang").addEventListener("change", onLangChangeFromControl);
  $("btn-refresh-live").addEventListener("click", loadLive);
  $("btn-config").addEventListener("click", openConfigModal);
  $("btn-config-close").addEventListener("click", closeConfigModal);
  $("config-modal-backdrop").addEventListener("click", closeConfigModal);
  $("btn-save-config").addEventListener("click", () => persistConfig("sidebar", true));
  $("btn-save-config-modal").addEventListener("click", async () => {
    await persistConfig("modal", true);
    closeConfigModal();
  });
  $("temp-unit").addEventListener("change", onTempUnitChange);
  $("cfg-temp-unit").addEventListener("change", onTempUnitChange);
  $("modal-temp-unit").addEventListener("change", onTempUnitChange);
  $("tz-offset").addEventListener("change", onTzChange);
  $("cfg-tz-offset").addEventListener("change", onTzChange);
  $("modal-tz-offset").addEventListener("change", onTzChange);
  $("btn-12h").addEventListener("click", () => {
    setRange12h();
    reloadCurrentView(true);
  });
  $("btn-buscar").addEventListener("click", () => reloadCurrentView(true));
  $("btn-excel").addEventListener("click", exportExcel);
  $("btn-mass-report").addEventListener("click", openReportModal);
  $("btn-report-close").addEventListener("click", closeReportModal);
  $("report-modal-backdrop")?.addEventListener("click", closeReportModal);
  $("btn-report-download")?.addEventListener("click", runMassReport);
  $("btn-report-cancel")?.addEventListener("click", cancelReportJob);
  $("btn-report-job-cancel")?.addEventListener("click", cancelReportJob);
  $("btn-report-job-reports")?.addEventListener("click", scrollToReportsPanel);
  $("btn-reports-refresh")?.addEventListener("click", loadReportsList);
  $("btn-report-dev-all")?.addEventListener("click", () => setReportChecks("[data-report-device]", true));
  $("btn-report-dev-none")?.addEventListener("click", () => setReportChecks("[data-report-device]", false));
  $("btn-report-month-all")?.addEventListener("click", () => setReportChecks("[data-report-month]", true));
  $("btn-report-month-none")?.addEventListener("click", () => setReportChecks("[data-report-month]", false));
  $("btn-layout-edit").addEventListener("click", toggleLayoutEdit);
  $("btn-layout-save").addEventListener("click", () => saveLayout(true));
  $("btn-layout-reset").addEventListener("click", resetLayout);
  $("btn-view-plan").addEventListener("click", openPlanModal);
  $("btn-plan-close").addEventListener("click", closePlanModal);
  $("plan-modal-backdrop").addEventListener("click", closePlanModal);
  ["prop-pretunel-col", "prop-pretunel-min", "prop-right-col"].forEach((id) => {
    $(id)?.addEventListener("input", onProportionChange);
  });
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

async function bootDashboard() {
  applyI18n();
  buildTagCheckboxes();
  buildDeviceList();
  setRange12h();
  updatePrefLabels();
  state.isSuper = sessionStorage.getItem(STORAGE_SUPER) === "1";
  updateSuperUi();
  await loadLayout();
  await loadReportsList();
  await resumeActiveReportJobIfAny();
  await loadLive();
  selectDevice("TUNEL333");
}

async function init() {
  state.deviceTzOffset = detectDeviceTzOffset();
  buildAllTzSelects();
  bindEvents();
  await loadConfig();
  applyI18n();
  updatePrefLabels();

  if (sessionStorage.getItem(STORAGE_AUTH) === "1") {
    state.isSuper = sessionStorage.getItem(STORAGE_SUPER) === "1";
    showApp();
    await bootDashboard();
  } else {
    showLogin();
  }
}

init();
