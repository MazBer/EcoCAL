const data = [
  { year: 2015, pm25: 34, pm10: 66, no2: 48, population: 14.657, vehicles: 3.15, traffic: 81, temperature: 15.1 },
  { year: 2016, pm25: 32, pm10: 63, no2: 47, population: 14.804, vehicles: 3.27, traffic: 83, temperature: 15.5 },
  { year: 2017, pm25: 36, pm10: 69, no2: 50, population: 15.029, vehicles: 3.39, traffic: 86, temperature: 15.9 },
  { year: 2018, pm25: 31, pm10: 61, no2: 46, population: 15.067, vehicles: 3.51, traffic: 88, temperature: 16.2 },
  { year: 2019, pm25: 29, pm10: 58, no2: 44, population: 15.462, vehicles: 3.65, traffic: 91, temperature: 16.7 },
  { year: 2020, pm25: 24, pm10: 49, no2: 36, population: 15.462, vehicles: 3.69, traffic: 62, temperature: 16.5 },
  { year: 2021, pm25: 27, pm10: 54, no2: 41, population: 15.840, vehicles: 3.82, traffic: 78, temperature: 16.1 },
  { year: 2022, pm25: 30, pm10: 59, no2: 43, population: 15.907, vehicles: 3.99, traffic: 89, temperature: 16.8 },
  { year: 2023, pm25: 26, pm10: 52, no2: 40, population: 15.655, vehicles: 4.11, traffic: 93, temperature: 17.4 },
  { year: 2024, pm25: 23, pm10: 47, no2: 38, population: 15.701, vehicles: 4.23, traffic: 95, temperature: 17.1 }
];

const variables = {
  pm25: { label: "PM2.5", unit: "µg/m³", color: "#238064" },
  pm10: { label: "PM10", unit: "µg/m³", color: "#18799a" },
  no2: { label: "NO₂", unit: "µg/m³", color: "#8a62a6" },
  population: { label: "Nüfus", unit: "milyon", color: "#df9f45" },
  vehicles: { label: "Motorlu taşıt", unit: "milyon", color: "#7467b4" },
  traffic: { label: "Trafik yoğunluğu", unit: "indeks", color: "#168ba4" },
  temperature: { label: "Sıcaklık", unit: "°C", color: "#dc6a54" }
};

let viewMode = "dual";
let startYear = 2015;
let endYear = 2024;
let selectedVariables = new Set(["population", "vehicles"]);
let hiddenSeries = new Set();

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
  if (key === "population") return value.toLocaleString("tr-TR", { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + " milyon";
  if (key === "vehicles") return value.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " milyon";
  if (key === "temperature") return value.toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " °C";
  return value.toLocaleString("tr-TR") + (variables[key].unit ? " " + variables[key].unit : "");
}

function normalize(value, values) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  return max === min ? 50 : ((value - min) / (max - min)) * 100;
}

function niceMax(value) {
  if (value <= 10) return 10;
  if (value <= 50) return 50;
  if (value <= 100) return 100;
  return Math.ceil(value / 20) * 20;
}

function linePath(points) {
  if (!points.length) return "";
  return points.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
}

function changeSummary(rows, key) {
  if (rows.length < 2) return { delta: 0, direction: "sabit", from: null, to: null };
  const first = rows[0][key];
  const last = rows[rows.length - 1][key];
  const delta = ((last - first) / first) * 100;
  return {
    delta,
    direction: Math.abs(delta) < 1 ? "sabit" : (delta > 0 ? "yükseliş" : "düşüş"),
    from: first,
    to: last
  };
}

function pearson(rows, keyA, keyB) {
  if (rows.length < 2) return 0;
  const a = rows.map(row => row[keyA]);
  const b = rows.map(row => row[keyB]);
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
  if (rows.length < 2) return null;
  let best = { index: 1, delta: -Infinity };
  rows.forEach((row, index) => {
    if (index === 0) return;
    const delta = ((row[key] - rows[index - 1][key]) / rows[index - 1][key]) * 100;
    if (Math.abs(delta) > Math.abs(best.delta)) best = { index, delta };
  });
  return best;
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
    const year = rows[jump.index].year;
    const previous = rows[jump.index - 1].year;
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

  const metricValues = rows.map(d => d[metric]);
  const leftMax = niceMax(Math.max(...metricValues));
  const rightKeys = [...selectedVariables].filter(key => key !== metric);
  const rightValues = rows.flatMap(row => rightKeys.map(key => row[key]));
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

  const xFor = (index) => rows.length === 1 ? margin.left + plotW / 2 : margin.left + (index / (rows.length - 1)) * plotW;
  rows.forEach((d, i) => {
    const x = xFor(i);
    html += `<text x="${x}" y="${height - 13}" text-anchor="middle" fill="#929d96" font-size="10">${d.year}</text>`;
  });

  const axisLabel = viewMode === "normalized" ? "Normalize edilmiş değer (0–100)" : variables[metric].unit;
  html += `<text x="${margin.left}" y="9" fill="#8d9991" font-size="9" font-weight="700">${axisLabel}</text>`;

  visible.forEach(key => {
    const isMetric = key === metric;
    const values = rows.map(d => d[key]);
    const points = rows.map((d, i) => {
      let yValue;
      if (viewMode === "normalized") yValue = normalize(d[key], values);
      else if (isMetric) yValue = d[key] / leftMax * 100;
      else yValue = d[key] / rightMax * 100;
      return { x: xFor(i), y: margin.top + plotH - yValue / 100 * plotH };
    });
    const color = isMetric ? variables[metric].color : variables[key].color;
    html += `<path d="${linePath(points)}" fill="none" stroke="${color}" stroke-width="${isMetric ? 3 : 2}" stroke-linecap="round" stroke-linejoin="round"/>`;
    points.forEach((p, i) => {
      html += `<circle cx="${p.x}" cy="${p.y}" r="${isMetric ? 4 : 3.5}" fill="#fbfcf9" stroke="${color}" stroke-width="2"/>`;
      html += `<circle class="hit-point" data-index="${i}" cx="${p.x}" cy="${p.y}" r="11" fill="transparent" style="cursor:crosshair"/>`;
    });
  });

  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = html;

  document.getElementById("chart-legend").innerHTML = [metric, ...selectedVariables].map(key => `
    <span class="legend-item ${hiddenSeries.has(key) ? "off" : ""}" data-key="${key}">
      <i style="background:${key === metric ? variables[metric].color : variables[key].color}"></i>${variables[key].label}
    </span>`).join("");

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
  const names = { pm25: "PM2.5", pm10: "PM10", no2: "NO₂" };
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
  const span = 2024 - 2015;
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
window.addEventListener("resize", () => render());
