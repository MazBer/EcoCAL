const data = [
  { year: 2015, pm25: 34, pm10: 66, no2: 48, population: 14.657, vehicles: 3.15, traffic: 81, temperature: 15.1 },
  { year: 2016, pm25: 32, pm10: 63, no2: 47, population: 14.804, vehicles: 3.27, traffic: 83, temperature: 15.5 },
  { year: 2017, pm25: 36, pm10: 69, no2: 50, population: 15.029, vehicles: 3.39, traffic: 86, temperature: 15.9 },
  { year: 2018, pm25: 31, pm10: 61, no2: 46, population: 15.067, vehicles: 3.51, traffic: 88, temperature: 16.2 },
  { year: 2019, pm25: 29, pm10: 58, no2: 44, population: 15.462, vehicles: 3.65, traffic: 91, temperature: 16.7 },
  { year: 2020, pm25: 24, pm10: 49, no2: 36, population: 15.462, vehicles: 3.69, traffic: 62, temperature: 16.5 },
  { year: 2021, pm25: 27, pm10: 34.79, no2: 42.68, o3: 32.16, population: 15.840, vehicles: 3.82, traffic: 78, temperature: 16.1 },
  { year: 2022, pm25: 30, pm10: 45.36, no2: 33.84, o3: 28.60, population: 15.907, vehicles: 3.99, traffic: 89, temperature: 16.8 },
  { year: 2023, pm25: 26, pm10: 38.10, no2: 35.72, o3: 30.48, population: 15.655, vehicles: 4.11, traffic: 93, temperature: 17.4 },
  { year: 2024, pm25: 23, pm10: 33.49, no2: 37.43, o3: 34.12, so2: 3.65, nox: 99.21, no: 34.26, population: 15.701, vehicles: 4.23, traffic: 95, temperature: 17.1 },
  { year: 2025, pm25: null, pm10: 34.43, no2: 37.38, o3: 32.42, population: null, vehicles: null, traffic: null, temperature: null },
  { year: 2026, pm25: null, pm10: 30.57, no2: 32.51, o3: 30.78, population: null, vehicles: null, traffic: null, temperature: null }
];

const variables = {
  pm25: { label: "PM2.5", unit: "µg/m³", color: "#238064" },
  pm10: { label: "PM10", unit: "µg/m³", color: "#18799a" },
  no2: { label: "NO₂", unit: "µg/m³", color: "#8a62a6" },
  population: { label: "Nüfus", unit: "milyon", color: "#df9f45" },
  vehicles: { label: "Motorlu taşıt", unit: "milyon", color: "#7467b4" },
  traffic: { label: "Trafik yoğunluğu", unit: "indeks", color: "#168ba4" },
  temperature: { label: "Sıcaklık", unit: "°C", color: "#dc6a54" },
  so2: { label: "SO₂", unit: "µg/m³", color: "#d5a72a" },
  nox: { label: "NOX", unit: "µg/m³", color: "#9b5f89" },
  no: { label: "NO", unit: "µg/m³", color: "#5f8f75" },
  o3: { label: "O₃", unit: "µg/m³", color: "#35a6a0" }
};

let viewMode = "dual";
let startYear = 2015;
let endYear = 2026;
let selectedVariables = new Set(["population", "vehicles"]);
let hiddenSeries = new Set();
let climateProjection = null;

const metricSelect = document.getElementById("metric-select");
const startSelect = document.getElementById("start-year");
const endSelect = document.getElementById("end-year");
const svg = document.getElementById("chart");
const tooltip = document.getElementById("tooltip");

function populateYearSelects() {
  const years = data.map(d => d.year);
  startSelect.innerHTML = years.map(y => `<option value="${y}">${y}</option>`).join("");
  endSelect.innerHTML = years.map(y => `<option value="${y}">${y}</option>`).join("");
  startSelect.value = String(startYear);
  endSelect.value = String(endYear);
}

function getFilteredData() {
  return data.filter(d => d.year >= startYear && d.year <= endYear);
}

function formatValue(key, value) {
  if (!Number.isFinite(value)) return "Veri yok";
  if (key === "population") return value.toLocaleString("tr-TR", { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + " milyon";
  if (key === "vehicles") return value.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " milyon";
  if (key === "temperature") return value.toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " °C";
  return value.toLocaleString("tr-TR") + (variables[key].unit ? " " + variables[key].unit : "");
}

function normalize(value, values) {
  const valid = values.filter(Number.isFinite);
  if (!Number.isFinite(value) || !valid.length) return null;
  const min = Math.min(...valid);
  const max = Math.max(...valid);
  return max === min ? 50 : ((value - min) / (max - min)) * 100;
}

function niceMax(value) {
  if (!Number.isFinite(value)) return 100;
  if (value <= 10) return 10;
  if (value <= 50) return 50;
  if (value <= 100) return 100;
  return Math.ceil(value / 20) * 20;
}

function linePath(points) {
  if (!points.length) return "";
  let path = "";
  let open = false;
  points.forEach(point => {
    if (!point || !Number.isFinite(point.x) || !Number.isFinite(point.y)) {
      open = false;
      return;
    }
    path += `${open ? "L" : "M"}${point.x.toFixed(1)},${point.y.toFixed(1)} `;
    open = true;
  });
  return path.trim();
}

function changeSummary(rows, key) {
  const validRows = rows.filter(row => Number.isFinite(row[key]));
  if (validRows.length < 2) return { delta: 0, direction: "sabit", from: null, to: null };
  const first = validRows[0][key];
  const last = validRows[validRows.length - 1][key];
  const delta = ((last - first) / first) * 100;
  return {
    delta,
    direction: Math.abs(delta) < 1 ? "sabit" : (delta > 0 ? "yükseliş" : "düşüş"),
    from: first,
    to: last
  };
}

function pearson(rows, keyA, keyB) {
  const validRows = rows.filter(row => Number.isFinite(row[keyA]) && Number.isFinite(row[keyB]));
  if (validRows.length < 2) return 0;
  const a = validRows.map(row => row[keyA]);
  const b = validRows.map(row => row[keyB]);
  const meanA = a.reduce((sum, value) => sum + value, 0) / a.length;
  const meanB = b.reduce((sum, value) => sum + value, 0) / b.length;
  let numerator = 0;
  let sumA = 0;
  let sumB = 0;
  for (let i = 0; i < rows.length; i++) {
    const deltaA = a[i] - meanA;
    const deltaB = b[i] - meanB;
    numerator += deltaA * deltaB;
    sumA += deltaA * deltaA;
    sumB += deltaB * deltaB;
  }
  const denominator = Math.sqrt(sumA * sumB);
  return denominator ? numerator / denominator : 0;
}

function findLargestJump(rows, key) {
  const validRows = rows.filter(row => Number.isFinite(row[key]));
  if (validRows.length < 2) return null;
  let best = null;
  validRows.forEach((row, index) => {
    if (index === 0) return;
    const delta = ((row[key] - validRows[index - 1][key]) / validRows[index - 1][key]) * 100;
    if (!best || Math.abs(delta) > Math.abs(best.delta)) {
      best = { previousYear: validRows[index - 1].year, year: row.year, delta };
    }
  });
  return best;
}

function linearForecast(rows, key, targetYear) {
  const validRows = rows.filter(row => Number.isFinite(row[key]));
  if (validRows.length < 2) return validRows[0]?.[key] ?? null;
  const meanX = validRows.reduce((sum, row) => sum + row.year, 0) / validRows.length;
  const meanY = validRows.reduce((sum, row) => sum + row[key], 0) / validRows.length;
  let numerator = 0;
  let denominator = 0;
  validRows.forEach(row => {
    numerator += (row.year - meanX) * (row[key] - meanY);
    denominator += (row.year - meanX) * (row.year - meanX);
  });
  const slope = denominator ? numerator / denominator : 0;
  const intercept = meanY - slope * meanX;
  return intercept + slope * targetYear;
}

function forecastStatus(key, current, predicted) {
  if (predicted == null || current == null) return "Tahmin üretilemedi";
  const delta = ((predicted - current) / Math.abs(current)) * 100;
  if (Math.abs(delta) < 3) return "Kısa sapmalı · dengeli";
  return `${Math.abs(delta).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}% ${delta >= 0 ? "artış riski" : "düşüş riski"}`;
}

function boundedForecast(key, value) {
  if (value == null) return null;
  if (key === "traffic") return Math.max(0, Math.min(100, value));
  return ["pm25", "pm10", "no2", "population", "vehicles"].includes(key) ? Math.max(0, value) : value;
}

function renderForecastChart(rows) {
  const metric = metricSelect.value;
  const activeKeys = [metric, ...selectedVariables].filter((key, index, keys) => keys.indexOf(key) === index);
  const wrap = document.getElementById("forecast-chart-wrap");
  const svg = document.getElementById("forecast-chart");
  const width = wrap.clientWidth;
  const height = wrap.clientHeight;
  const margin = { top: 18, right: 16, bottom: 34, left: 38 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const startYear = rows[0]?.year ?? 2015;
  const endYear = 2074;
  const xFor = year => margin.left + ((year - startYear) / (endYear - startYear)) * plotW;

  let html = "";
  for (let i = 0; i <= 5; i++) {
    const y = margin.top + plotH - (i / 5) * plotH;
    html += `<line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" stroke="#edf0ec" stroke-width="1"/>`;
    html += `<text x="${margin.left - 8}" y="${y + 4}" text-anchor="end" fill="#929d96" font-size="9">${i * 20}</text>`;
  }
  [2024, 2035, 2055, 2074].forEach(year => {
    if (year < startYear) return;
    const x = xFor(year);
    html += `<text x="${x}" y="${height - 12}" text-anchor="middle" fill="#929d96" font-size="9">${year}</text>`;
  });
  const separatorX = xFor(2024);
  html += `<line x1="${separatorX}" y1="${margin.top}" x2="${separatorX}" y2="${margin.top + plotH}" stroke="#d6ded6" stroke-width="1" stroke-dasharray="4 4"/>`;
  html += `<rect x="${separatorX}" y="${margin.top}" width="${width - margin.right - separatorX}" height="${plotH}" fill="#f7faf7" opacity=".7"/>`;
  html += `<text x="${width - margin.right - 4}" y="${margin.top + 10}" text-anchor="end" fill="#91a097" font-size="8" font-weight="700">TAHMİN</text>`;

  activeKeys.forEach(key => {
    const allHistorical = data.filter(row => row.year >= startYear && row.year <= 2024);
    const historicalValues = allHistorical.map(row => row[key]).filter(Number.isFinite);
    if (!historicalValues.length) return;
    const min = Math.min(...historicalValues);
    const max = Math.max(...historicalValues);
    const normalize = value => max === min ? 50 : ((value - min) / (max - min)) * 100;
    const predictedPoints = [];
    const bridgeRow = data.find(row => row.year === 2024);
    if (bridgeRow && Number.isFinite(bridgeRow[key])) {
      predictedPoints.push({ year: 2024, value: bridgeRow[key] });
    }
    for (let year = 2035; year <= 2074; year += 5) predictedPoints.push({
      year,
      value: boundedForecast(key, linearForecast(rows, key, year))
    });

    const forecastValues = predictedPoints.map(point => point.value).filter(value => value != null);
    const combinedMin = Math.min(min, ...forecastValues);
    const combinedMax = Math.max(max, ...forecastValues);
    const normalizeCombined = value => combinedMax === combinedMin ? 50 : ((value - combinedMin) / (combinedMax - combinedMin)) * 100;
    const historicalPoints = allHistorical.map(row => ({
      x: xFor(row.year),
      y: margin.top + plotH - normalizeCombined(row[key]) / 100 * plotH
    }));
    const futurePoints = predictedPoints.map(point => ({
      x: xFor(point.year),
      y: margin.top + plotH - normalizeCombined(point.value) / 100 * plotH
    }));

    const color = variables[key].color;
    html += `<path d="${linePath(historicalPoints)}" fill="none" stroke="${color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>`;
    html += `<path d="${linePath(futurePoints)}" fill="none" stroke="${color}" stroke-width="2.5" stroke-dasharray="7 5" stroke-linecap="round" stroke-linejoin="round" opacity=".9"/>`;
    historicalPoints.forEach(point => {
      html += `<circle cx="${point.x}" cy="${point.y}" r="2.8" fill="#fbfcf9" stroke="${color}" stroke-width="1.5"/>`;
    });
    futurePoints.forEach((point, index) => {
      html += `<circle cx="${point.x}" cy="${point.y}" r="3" fill="#fbfcf9" stroke="${color}" stroke-width="1.5"/>`;
      html += `<circle class="forecast-hit-point" data-key="${key}" data-year="${predictedPoints[index].year}" cx="${point.x}" cy="${point.y}" r="9" fill="transparent"/>`;
    });
  });

  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = html;
  document.getElementById("forecast-legend").innerHTML = activeKeys.map(key =>
    `<span class="forecast-legend-item"><i style="background:${variables[key].color}"></i>${variables[key].label}</span>`
  ).join("");

  const tooltip = document.getElementById("forecast-tooltip");
  document.querySelectorAll(".forecast-hit-point").forEach(point => {
    point.addEventListener("mouseenter", event => {
      const key = point.dataset.key;
      const year = Number(point.dataset.year);
      const value = boundedForecast(key, linearForecast(rows, key, year));
      tooltip.innerHTML = `<strong>${year}</strong><div class="tooltip-row"><span>${variables[key].label}</span><b>${formatValue(key, value)}</b></div>`;
      tooltip.style.display = "block";
      const rect = wrap.getBoundingClientRect();
      tooltip.style.left = `${Math.min(event.clientX - rect.left + 10, rect.width - tooltip.offsetWidth - 4)}px`;
      tooltip.style.top = `${Math.max(event.clientY - rect.top - 46, 4)}px`;
    });
    point.addEventListener("mouseleave", () => tooltip.style.display = "none");
  });
}

function renderVariableDetails(rows) {
  const metric = metricSelect.value;
  const activeKeys = [metric, ...selectedVariables].filter((key, index, keys) => keys.indexOf(key) === index);
  const grid = document.getElementById("variable-detail-grid");

  grid.innerHTML = activeKeys.map(key => {
    const trend = changeSummary(rows, key);
    const jump = findLargestJump(rows, key);
    const correlations = activeKeys
      .filter(otherKey => otherKey !== key)
      .map(otherKey => ({ key: otherKey, value: pearson(rows, key, otherKey) }))
      .sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
    const strongest = correlations[0];
    const correlationText = strongest
      ? `${variables[strongest.key].label} ile r = ${strongest.value.toFixed(2)} (${Math.abs(strongest.value) >= 0.7 ? "güçlü" : Math.abs(strongest.value) >= 0.4 ? "orta" : "zayıf"} ${strongest.value >= 0 ? "pozitif" : "negatif"})`
      : "Henüz karşılaştırılabilir başka değişken yok";
    const jumpText = jump
      ? `${jump.previousYear}–${jump.year}: ${jump.delta >= 0 ? "+" : ""}${jump.delta.toFixed(1)}%`
      : "Tek yıllık veya değişim yok";
    const first = rows[0]?.[key];
    const last = rows[rows.length - 1]?.[key];
    const detail = key === metric
      ? `Hava kirliliği ana metriği olarak seçildi. ${trend.direction === "sabit" ? "Seçili dönem genelinde dengeli seyir" : `Seçili dönemde ${trend.direction}`}.`
      : `${variables[key].label}, seçili dönemde ${trend.direction} eğilimde görünüyor.`;

    return `
      <article class="variable-detail" style="--series-color:${variables[key].color}">
        <div class="variable-detail-top">
          <strong>${variables[key].label}</strong>
          <span>${rows.length ? formatValue(key, last) : "Veri yok"}</span>
        </div>
        <p><strong>${detail}</strong><br>
        Dönem değişimi: ${rows.length > 1 ? formatValue(key, first) : "—"} → ${rows.length ? formatValue(key, last) : "—"} ·
        Belirgin hareket: ${jumpText}<br>
        Korelasyon: ${correlationText}. Korelasyon, neden-sonuç değildir.</p>
      </article>`;
  }).join("");
}

function renderForecast(rows) {
  const metric = metricSelect.value;
  const activeKeys = [metric, ...selectedVariables].filter((key, index, keys) => keys.indexOf(key) === index);
  const grid = document.getElementById("forecast-grid");
  const targetYears = [2035, 2055, 2074];
  const lastYear = rows[rows.length - 1]?.year;
  const currentYear = lastYear ?? 2024;

  grid.innerHTML = activeKeys.map(key => {
    const latestObservation = [...rows].reverse().find(row => Number.isFinite(row[key]));
    const current = latestObservation?.[key] ?? null;
    const trend = linearForecast(rows, key, 2074);
    const status = forecastStatus(key, current, trend);
    const yearsHtml = targetYears.map(year => {
      const bounded = boundedForecast(key, linearForecast(rows, key, year));
      return `<div><span>${year}</span><b>${bounded == null ? "—" : formatValue(key, bounded)}</b></div>`;
    }).join("");

    return `
      <article class="forecast-card" style="--series-color:${variables[key].color}">
        <div class="forecast-card-header"><i></i><strong>${variables[key].label}</strong></div>
        <div class="forecast-years">${yearsHtml}</div>
        <p><strong>${status}</strong> · Son gözlem: ${latestObservation ? latestObservation.year : "yok"}. Doğrusal trend senaryosudur.</p>
      </article>`;
  }).join("");
}

function formatClimateNumber(value, digits = 1, signed = false) {
  const formatted = Number(value).toLocaleString("tr-TR", { maximumFractionDigits: digits });
  return signed && value > 0 ? `+${formatted}` : formatted;
}

function renderClimateChart() {
  const svg = document.getElementById("climate-chart");
  const wrap = svg.parentElement;
  const width = wrap.clientWidth || 640;
  const height = 250;
  const margin = { top: 16, right: 24, bottom: 36, left: 52 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const scenarios = climateProjection.scenarios;
  const selectedWarming = new Set(
    [...document.querySelectorAll("#climate-scenario-controls input:checked")]
      .map(input => Number(input.value))
  );
  const visible = scenarios.filter(item => selectedWarming.has(item.warmingC));
  const yValues = visible.flatMap(item => item.additionalExceedanceDaysBootstrap95);
  const rawMin = Math.min(0, ...yValues);
  const rawMax = Math.max(1, ...yValues);
  const padding = Math.max((rawMax - rawMin) * 0.12, 0.5);
  const yMin = rawMin - padding;
  const yMax = rawMax + padding;
  const xFor = warming => margin.left + ((warming - 1) / 2) * plotWidth;
  const yFor = value => margin.top + (yMax - value) / (yMax - yMin) * plotHeight;
  let html = "";

  for (let tick = 0; tick <= 4; tick++) {
    const value = yMin + (yMax - yMin) * tick / 4;
    const y = yFor(value);
    html += `<line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" stroke="${Math.abs(value) < 1e-8 ? "#aebbb1" : "#edf0ec"}" stroke-width="${Math.abs(value) < 1e-8 ? 1.5 : 1}" ${Math.abs(value) < 1e-8 ? 'stroke-dasharray="4 4"' : ""}/>`;
    html += `<text x="${margin.left - 8}" y="${y + 3}" text-anchor="end" fill="#929d96" font-size="9">${formatClimateNumber(value, 1)}</text>`;
  }
  [1, 2, 3].forEach(warming => {
    html += `<text x="${xFor(warming)}" y="${height - 12}" text-anchor="middle" fill="#68766e" font-size="10">+${warming}°C</text>`;
  });

  if (visible.length > 1) {
    const upper = visible.map(item => `${xFor(item.warmingC)},${yFor(item.additionalExceedanceDaysBootstrap95[1])}`);
    const lower = [...visible].reverse().map(item => `${xFor(item.warmingC)},${yFor(item.additionalExceedanceDaysBootstrap95[0])}`);
    html += `<path d="M${upper.join(" L")} L${lower.join(" L")} Z" fill="#4d9d75" opacity=".14"/>`;
  }
  if (visible.length > 1) {
    html += `<path d="${visible.map((item, index) => `${index ? "L" : "M"}${xFor(item.warmingC)},${yFor(item.additionalExceedanceDaysPerSummer)}`).join(" ")}" fill="none" stroke="#347b56" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>`;
  }
  visible.forEach(item => {
    const x = xFor(item.warmingC);
    const low = item.additionalExceedanceDaysBootstrap95[0];
    const high = item.additionalExceedanceDaysBootstrap95[1];
    const y = yFor(item.additionalExceedanceDaysPerSummer);
    const title = `+${item.warmingC}°C: ${formatClimateNumber(item.additionalExceedanceDaysPerSummer, 1, true)} gün/yaz; bootstrap %95 ${formatClimateNumber(low, 1, true)} ile ${formatClimateNumber(high, 1, true)}`;
    html += `<g><title>${title}</title><line x1="${x}" y1="${yFor(high)}" x2="${x}" y2="${yFor(low)}" stroke="#347b56" stroke-width="2"/>`;
    html += `<line x1="${x - 5}" y1="${yFor(high)}" x2="${x + 5}" y2="${yFor(high)}" stroke="#347b56" stroke-width="2"/>`;
    html += `<line x1="${x - 5}" y1="${yFor(low)}" x2="${x + 5}" y2="${yFor(low)}" stroke="#347b56" stroke-width="2"/>`;
    html += `<circle cx="${x}" cy="${y}" r="5" fill="#fff" stroke="#347b56" stroke-width="2.5"/></g>`;
  });
  if (!visible.length) {
    html += `<text x="${width / 2}" y="${height / 2}" text-anchor="middle" fill="#8b9690" font-size="12">Grafikte göstermek için bir senaryo seçin</text>`;
  }

  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = html;
}

function renderClimatePenalty() {
  if (!climateProjection) return;
  const { metadata, temperatureEffect, baseline, validation, scenarios } = climateProjection;
  const [credibleLow, credibleHigh] = temperatureEffect.posteriorCredible95;
  const [bootstrapLow, bootstrapHigh] = temperatureEffect.bootstrap95;
  document.getElementById("climate-k").textContent =
    `${formatClimateNumber(temperatureEffect.estimate, 2, true)} µg/m³`;
  document.getElementById("climate-k-interval").textContent =
    `Bayesyen inanılırlık %95: ${formatClimateNumber(credibleLow, 2, true)}–${formatClimateNumber(credibleHigh, 2, true)} · Bootstrap %95: ${formatClimateNumber(bootstrapLow, 2, true)}–${formatClimateNumber(bootstrapHigh, 2, true)}`;
  document.getElementById("climate-baseline").textContent =
    `${formatClimateNumber(baseline.expectedExceedanceDaysPerSummer)} gün`;
  document.getElementById("climate-baseline-interval").textContent =
    `Bootstrap %95: ${formatClimateNumber(baseline.bootstrap95[0])}–${formatClimateNumber(baseline.bootstrap95[1])} gün/yaz · Tarihsel model çıktısı: ${formatClimateNumber(baseline.historicalModelledExceedanceDaysPerSummer)} gün/yaz`;
  document.getElementById("climate-rmse").textContent =
    `${formatClimateNumber(validation.ozoneRmseUgM3, 1)} µg/m³`;
  document.getElementById("climate-status").textContent =
    `${metadata.period.startYear}–${metadata.period.endYear} · ${metadata.districts.length} ilçe · ${metadata.observationCount.toLocaleString("tr-TR")} ilçe-gün kaydı`;

  document.getElementById("climate-scenario-cards").innerHTML = scenarios.map(item => `
    <article class="climate-scenario-card" data-scenario="${item.warmingC}">
      <div><strong>+${item.warmingC}°C</strong><span>Isınma senaryosu</span></div>
      <p>Ozon değişimi: <b>${formatClimateNumber(item.ozoneChangeUgM3, 1, true)} µg/m³</b><br>
      Eşik aşımı: <b>${formatClimateNumber(item.additionalExceedanceDaysPerSummer, 1, true)} gün/yaz</b><br>
      Bootstrap %95: ${formatClimateNumber(item.additionalExceedanceDaysBootstrap95[0], 1, true)}–${formatClimateNumber(item.additionalExceedanceDaysBootstrap95[1], 1, true)} gün</p>
      <small>Toplam beklenen: ${formatClimateNumber(item.expectedExceedanceDaysPerSummer, 1)} gün/yaz</small>
    </article>`).join("");
  document.querySelectorAll(".climate-scenario-card").forEach(card => {
    const control = document.querySelector(`#climate-scenario-controls input[value="${card.dataset.scenario}"]`);
    card.classList.toggle("is-off", !control.checked);
  });

  const strongestScenario = scenarios[scenarios.length - 1];
  const probabilityText =
    `Bayesyen posterior örneklerinde sıcaklık katsayısının pozitif olma oranı ${(temperatureEffect.probabilityPositive * 100).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}%; bu örneklem oranıdır, nedensellik göstermez.`;
  document.getElementById("climate-commentary").innerHTML =
    `<strong>Veri odaklı yorum:</strong> +3°C senaryosunda ortalama model ilçesi için beklenen ek aşım ${formatClimateNumber(strongestScenario.additionalExceedanceDaysPerSummer, 1, true)} gün/yaz (bootstrap %95: ${formatClimateNumber(strongestScenario.additionalExceedanceDaysBootstrap95[0], 1, true)}–${formatClimateNumber(strongestScenario.additionalExceedanceDaysBootstrap95[1], 1, true)}). ${probabilityText} Bu ilişki, diğer model girdileri sabitken hesaplanmıştır; nedensellik veya tüm İstanbul için kesin gün sayısı anlamına gelmez.`;

  document.getElementById("climate-method-copy").innerHTML = `
    <p><strong>Veri:</strong> ${metadata.source}. Ozon serisi atmosfer kimyası model çıktısıdır, istasyon ölçümü değildir. Haziran–Ağustos ${metadata.period.startYear}–${metadata.period.endYear}; ${metadata.districts.join(", ")} ilçeleri, ${metadata.observationCount.toLocaleString("tr-TR")} ilçe-gün kaydı. ${metadata.coverageNote}</p>
    <p><strong>Model:</strong> Günlük en yüksek 8 saatlik ozon ortalaması; sıcaklığın doğrusal ve karesel terimleri, güneş ışınımı, nem, rüzgâr, yağış, NO₂, yaz içi mevsimsellik, yıl eğilimi ve ilçe sabit etkileriyle Bayesyen regresyon. k, ortalama yaz sıcaklığındaki marjinal değişimdir; diğer etkenler sabit tutulur.</p>
    <p><strong>Belirsizlik:</strong> k aralığı Bayesyen posterior %95 inanılırlık aralığıdır. Senaryo bantları, yaz yıllarını bütün olarak yeniden örnekleyen ${metadata.bootstrapReplicates} bootstrap tekrarındaki katsayı ve artık belirsizliğinden elde edilir. Doğrulama, bir yaz yılını sırayla dışarıda bırakan çapraz doğrulamadır.</p>
    <p><strong>Eşik yorumu:</strong> ${metadata.thresholdNote} Aşım sayısı, dört model ilçesindeki beklenen günlük olasılıkların ortalamasından tipik ilçe-yaz başına hesaplanır; ilçe sayıları toplanarak İstanbul geneli toplam gün üretilmez.</p>
    <p><strong>Sınırlar:</strong> ${metadata.interpretationNote} ${metadata.uncertaintyNote}</p>`;

  renderClimateChart();
}

function renderAssessment(rows) {
  const metric = metricSelect.value;
  const metricName = variables[metric].label;
  const metricTrend = changeSummary(rows, metric);
  const firstYear = rows[0]?.year;
  const lastYear = rows[rows.length - 1]?.year;

  const trendText = rows.length < 2
    ? `<strong>${firstYear} yılına ait tek yıllık gözlem gösteriliyor.</strong> Eğilim yorumu için en az iki yıl seçin.`
    : `<strong>${metricName} ${metricTrend.direction} eğiliminde.</strong> ${firstYear}–${lastYear} aralığında ${metricName} ${formatValue(metric, metricTrend.to)} seviyesinden ${Math.abs(metricTrend.delta).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}% ${metricTrend.delta >= 0 ? "yüksek" : "düşük"} seviyeye ulaştı.`;

  const jump = findLargestJump(rows, metric);
  let jumpText = "<strong>Belirgin sıçrama yok.</strong>";
  if (jump) {
    const year = jump.year;
    const previous = jump.previousYear;
    jumpText = `<strong>${previous}–${year} dönemi öne çıkıyor.</strong> ${metricName}, önceki yıla göre yaklaşık ${Math.abs(jump.delta).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}% ${jump.delta >= 0 ? "arttı" : "azaldı"}.`;
  }

  const activeKeys = [...selectedVariables].filter(key => !hiddenSeries.has(key));
  let correlationText = "<strong>Karşılaştırma etmeni seçilmedi.</strong> Birden fazla değişken seçerek yıllık eşzamanlı hareketleri inceleyebilirsiniz.";
  if (activeKeys.length) {
    const correlations = activeKeys.map(key => ({ key, value: pearson(rows, metric, key) }))
      .sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
    const strongest = correlations[0];
    if (strongest) {
      const strength = Math.abs(strongest.value) >= 0.7 ? "güçlü" : (Math.abs(strongest.value) >= 0.4 ? "orta" : "zayıf");
      const direction = strongest.value >= 0 ? "pozitif" : "negatif";
      correlationText = `<strong>${variables[strongest.key].label} ile ${strength} ${direction} ilişki.</strong> Seçili aralıkta Pearson korelasyonu r = ${strongest.value.toFixed(2)}. Bu eşzamanlılık olası bir bağlantı işaretidir, neden-sonuç kanıtı değildir.`;
    }
  }

  document.getElementById("trend-summary").innerHTML = trendText;
  document.getElementById("jump-summary").innerHTML = jumpText;
  document.getElementById("correlation-summary").innerHTML = correlationText;
  document.getElementById("confidence-badge").textContent = rows.length >= 6 ? "Yıllık örnek" : "Sınırlı dönem";
  renderVariableDetails(rows);
  renderForecast(rows);
  renderForecastChart(rows);
}

function render() {
  const rows = getFilteredData();
  const metric = metricSelect.value;
  const selected = [metric, ...selectedVariables];
  const visible = selected.filter(key => !hiddenSeries.has(key));
  const wrap = document.getElementById("chart-wrap");
  const width = wrap.clientWidth;
  const height = wrap.clientHeight;
  const margin = { top: 18, right: viewMode === "dual" ? 58 : 28, bottom: 38, left: 46 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;

  const metricValues = rows.map(d => d[metric]).filter(Number.isFinite);
  const leftMax = metricValues.length ? niceMax(Math.max(...metricValues)) : 100;
  const rightKeys = [...selectedVariables].filter(key => key !== metric);
  const rightValues = rows.flatMap(row => rightKeys.map(key => row[key])).filter(Number.isFinite);
  const rightMax = viewMode === "dual" && rightValues.length ? niceMax(Math.max(...rightValues)) : 100;

  let html = "";
  const gridCount = 5;
  for (let i = 0; i <= gridCount; i++) {
    const y = margin.top + plotH - (i / gridCount) * plotH;
    html += `<line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" stroke="#edf0ec" stroke-width="1"/>`;
    const leftValue = viewMode === "normalized" ? (i / gridCount) * 100 : (i / gridCount) * leftMax;
    html += `<text x="${margin.left - 10}" y="${y + 4}" text-anchor="end" fill="#929d96" font-size="10">${Math.round(leftValue)}</text>`;
  }

  if (viewMode === "dual") {
    for (let i = 0; i <= gridCount; i++) {
      const y = margin.top + plotH - (i / gridCount) * plotH;
      const rightValue = rightKeys.length ? (i / gridCount) * rightMax : 0;
      html += `<text x="${width - margin.right + 10}" y="${y + 4}" text-anchor="start" fill="#929d96" font-size="10">${rightValue.toFixed(rightMax < 20 ? 1 : 0)}</text>`;
    }
  } else {
    html += `<text x="${width - margin.right + 10}" y="${margin.top + 4}" fill="#929d96" font-size="9">100%</text>`;
  }

  const minYear = rows[0]?.year ?? 2015;
  const maxYear = rows[rows.length - 1]?.year ?? minYear;
  const xFor = (yearOrIndex) => {
    const year = typeof yearOrIndex === "number" && yearOrIndex >= 1900 ? yearOrIndex : rows[yearOrIndex]?.year;
    if (minYear === maxYear) return margin.left + plotW / 2;
    return margin.left + ((year - minYear) / (maxYear - minYear)) * plotW;
  };
  const visibleKeys = selected.filter(key => !hiddenSeries.has(key));
  const step = rows.length > 1 ? plotW / (rows.length - 1) : plotW;
  const labelEvery = Math.max(1, Math.ceil(38 / Math.max(step, 1)));
  rows.forEach((row, index) => {
    const hasVisibleValue = visibleKeys.some(key => Number.isFinite(row[key]));
    if (hasVisibleValue || rows.length < 2) return;
    const halfStep = step / 2;
    const left = index === 0 ? margin.left : xFor(row.year) - halfStep;
    const right = index === rows.length - 1 ? width - margin.right : xFor(row.year) + halfStep;
    html += `<rect x="${left}" y="${margin.top}" width="${Math.max(0, right - left)}" height="${plotH}" fill="#f3f5f2" opacity=".8"/>`;
    html += `<text x="${xFor(row.year)}" y="${margin.top + 13}" text-anchor="middle" fill="#9aa49d" font-size="8">Veri yok</text>`;
  });
  rows.forEach((d, i) => {
    if (i !== 0 && i !== rows.length - 1 && i % labelEvery !== 0) return;
    const x = xFor(d.year);
    html += `<text x="${x}" y="${height - 13}" text-anchor="middle" fill="#929d96" font-size="10">${d.year}</text>`;
  });

  const axisLabel = viewMode === "normalized" ? "Normalize edilmiş değer (0–100)" : variables[metric].unit;
  html += `<text x="${margin.left}" y="9" fill="#8d9991" font-size="9" font-weight="700">${axisLabel}</text>`;

  visible.forEach(key => {
    const isMetric = key === metric;
    const values = rows.map(d => d[key]).filter(Number.isFinite);
    const points = rows.map((d, i) => {
      if (!Number.isFinite(d[key])) return null;
      let yValue;
      if (viewMode === "normalized") yValue = normalize(d[key], values);
      else if (isMetric) yValue = d[key] / leftMax * 100;
      else yValue = d[key] / rightMax * 100;
      return { x: xFor(d.year), y: margin.top + plotH - yValue / 100 * plotH };
    });
    const color = isMetric ? variables[metric].color : variables[key].color;
    html += `<path d="${linePath(points)}" fill="none" stroke="${color}" stroke-width="${isMetric ? 3 : 2}" stroke-linecap="round" stroke-linejoin="round"/>`;
    points.filter(Boolean).forEach((p) => {
      html += `<circle cx="${p.x}" cy="${p.y}" r="${isMetric ? 4 : 3.5}" fill="#fbfcf9" stroke="${color}" stroke-width="2"/>`;
      const rowIndex = rows.findIndex(row => xFor(row.year) === p.x);
      html += `<circle class="hit-point" data-index="${rowIndex}" cx="${p.x}" cy="${p.y}" r="11" fill="transparent" style="cursor:crosshair"/>`;
    });
  });

  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = html;

  document.getElementById("chart-legend").innerHTML = [metric, ...selectedVariables].map(key => {
    const availableYears = rows.filter(row => Number.isFinite(row[key])).map(row => row.year);
    const coverage = availableYears.length
      ? `${availableYears[0]}–${availableYears[availableYears.length - 1]}`
      : "veri yok";
    return `<span class="legend-item ${hiddenSeries.has(key) ? "off" : ""}" data-key="${key}">
      <i style="background:${variables[key].color}"></i>${variables[key].label}<small>${coverage}</small>
    </span>`;
  }).join("");

  document.querySelectorAll(".legend-item").forEach(item => {
    item.addEventListener("click", () => toggleSeries(item.dataset.key));
  });

  document.querySelectorAll(".hit-point").forEach(point => {
    point.addEventListener("mouseenter", () => showTooltip(Number(point.dataset.index), rows, metric, visible));
    point.addEventListener("mousemove", event => positionTooltip(event, wrap));
    point.addEventListener("mouseleave", () => tooltip.style.display = "none");
  });

  renderAssessment(rows);
}

function showTooltip(index, rows, metric, visible) {
  const row = rows[index];
  tooltip.innerHTML = `<strong>${row.year}</strong>` + visible.map(key =>
    `<div class="tooltip-row"><span>${variables[key].label}</span><b>${formatValue(key, row[key])}</b></div>`
  ).join("");
  tooltip.style.display = "block";
}

function positionTooltip(event, wrap) {
  const rect = wrap.getBoundingClientRect();
  const x = event.clientX - rect.left;
  const y = event.clientY - rect.top;
  const tooltipWidth = tooltip.offsetWidth;
  tooltip.style.left = `${Math.min(x + 12, rect.width - tooltipWidth - 4)}px`;
  tooltip.style.top = `${Math.max(y - 20, 4)}px`;
}

function toggleSeries(key) {
  if (hiddenSeries.has(key)) hiddenSeries.delete(key);
  else hiddenSeries.add(key);
  render();
}

document.getElementById("variable-controls").addEventListener("change", event => {
  if (!event.target.matches('input[type="checkbox"]')) return;
  if (event.target.checked) selectedVariables.add(event.target.value);
  else {
    selectedVariables.delete(event.target.value);
    hiddenSeries.delete(event.target.value);
  }
  render();
});

document.getElementById("view-mode").addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  viewMode = button.dataset.mode;
  document.querySelectorAll("#view-mode button").forEach(b => b.classList.toggle("active", b === button));
  render();
});

metricSelect.addEventListener("change", () => {
  const names = { pm25: "PM2.5", pm10: "PM10", no2: "NO₂", so2: "SO₂", nox: "NOX", no: "NO", o3: "O₃" };
  document.getElementById("chart-title").textContent = `Yıllara göre ${names[metricSelect.value]} ve ilişkili değişkenler`;
  render();
});

startSelect.addEventListener("change", () => {
  startYear = Number(startSelect.value);
  if (startYear > endYear) { endYear = startYear; endSelect.value = String(endYear); }
  updateRange();
  render();
});
endSelect.addEventListener("change", () => {
  endYear = Number(endSelect.value);
  if (endYear < startYear) { startYear = endYear; startSelect.value = String(startYear); }
  updateRange();
  render();
});

function updateRange() {
  document.getElementById("chart-subtitle").textContent = `${startYear}–${endYear} · İstanbul`;
  const span = 2026 - 2015;
  const left = (startYear - 2015) / span * 100;
  const right = (endYear - 2015) / span * 100;
  document.getElementById("range-fill").style.width = `${right - left}%`;
  document.getElementById("range-fill").style.marginLeft = `${left}%`;
}

document.querySelectorAll("[data-scroll]").forEach(button => {
  button.addEventListener("click", () => document.querySelector(button.dataset.scroll)?.scrollIntoView({ behavior: "smooth" }));
});

document.getElementById("refresh-button").addEventListener("click", event => {
  const icon = event.currentTarget.querySelector("svg");
  icon.animate([{ transform: "rotate(0deg)" }, { transform: "rotate(360deg)" }], { duration: 450 });
  render();
});

populateYearSelects();
updateRange();
render();
window.addEventListener("resize", render);

fetch("data/kandilli/annual_2024.json")
  .then(response => {
    if (!response.ok) throw new Error("Kandilli 2024 verisi yüklenemedi");
    return response.json();
  })
  .then(kandilli => {
    const row2024 = data.find(row => row.year === 2024);
    if (!row2024) return;
    row2024.so2 = kandilli.so2;
    row2024.nox = kandilli.nox;
    row2024.no = kandilli.no;
    render();
  })
  .catch(error => console.error(error.message));

fetch("ibb_hava/annual_2021_2026.json")
  .then(response => {
    if (!response.ok) throw new Error("İBB yıllık verisi yüklenemedi");
    return response.json();
  })
  .then(ibb => {
    ibb.annual.forEach(annual => {
      let row = data.find(item => item.year === annual.year);
      if (!row) {
        row = { year: annual.year, pm25: null, population: null, vehicles: null, traffic: null, temperature: null };
        data.push(row);
        data.sort((a, b) => a.year - b.year);
      }
      row.pm10 = annual.pm10;
      row.no2 = annual.no2;
      row.o3 = annual.o3;
      row.ibbStatus = annual.status;
    });
    populateYearSelects();
    startYear = 2015;
    endYear = 2026;
    startSelect.value = "2015";
    endSelect.value = "2026";
    updateRange();
    render();
  })
  .catch(error => console.error(error.message));

document.getElementById("climate-scenario-controls").addEventListener("change", event => {
  if (!event.target.matches('input[type="checkbox"]') || !climateProjection) return;
  document.querySelectorAll(".climate-scenario-card").forEach(card => {
    const control = document.querySelector(`#climate-scenario-controls input[value="${card.dataset.scenario}"]`);
    card.classList.toggle("is-off", !control.checked);
  });
  renderClimateChart();
});

fetch("data/ozone_climate_projection.json")
  .then(response => {
    if (!response.ok) throw new Error("Ozon iklim senaryosu modeli yüklenemedi");
    return response.json();
  })
  .then(result => {
    if (!result.temperatureEffect || !result.baseline || !Array.isArray(result.scenarios)) {
      throw new Error("Ozon iklim senaryosu çıktısının şeması geçersiz");
    }
    climateProjection = result;
    renderClimatePenalty();
  })
  .catch(error => {
    const status = document.getElementById("climate-status");
    status.textContent = "Model yüklenemedi";
    status.classList.add("is-error");
    document.getElementById("climate-commentary").textContent =
      "Senaryo değerlendirmesi gösterilemiyor. Model JSON çıktısının mevcut ve geçerli olduğunu kontrol edin.";
    console.error(error.message);
  });
