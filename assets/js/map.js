const mapState = {
  boundaries: null,
  measurements: null,
  metric: "pm10",
  year: "2026",
  selectedDistrict: null
};

const metricNames = { pm10: "PM10", no2: "NO₂", o3: "O₃" };
const mapPalette = ["#d7eee1", "#a4d5ba", "#62b58c", "#25865e", "#145d42"];
const svgNS = "http://www.w3.org/2000/svg";
const mapSvg = document.getElementById("district-map");
const mapVisual = document.getElementById("map-visual");
const mapTooltip = document.getElementById("map-tooltip");

function createSvgElement(tag, attributes = {}) {
  const element = document.createElementNS(svgNS, tag);
  Object.entries(attributes).forEach(([name, value]) => element.setAttribute(name, value));
  return element;
}

function normalizeDistrict(name) {
  return name
    .toLocaleLowerCase("tr-TR")
    .replaceAll("ı", "i")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function getMeasurements() {
  const records = mapState.measurements.years[mapState.year] || [];
  return new Map(
    records
      .filter(record => record.metric === mapState.metric)
      .map(record => [normalizeDistrict(record.district), record])
  );
}

function collectPositions(coordinates, result = []) {
  if (typeof coordinates[0] === "number") {
    result.push(coordinates);
  } else {
    coordinates.forEach(item => collectPositions(item, result));
  }
  return result;
}

function getProjection(features, width, height) {
  const positions = features.flatMap(feature => collectPositions(feature.geometry.coordinates));
  const longitudes = positions.map(point => point[0]);
  const latitudes = positions.map(point => point[1]);
  const minLon = Math.min(...longitudes);
  const maxLon = Math.max(...longitudes);
  const minLat = Math.min(...latitudes);
  const maxLat = Math.max(...latitudes);
  const padding = 22;
  const scale = Math.min(
    (width - padding * 2) / (maxLon - minLon),
    (height - padding * 2) / (maxLat - minLat)
  );
  const drawnWidth = (maxLon - minLon) * scale;
  const drawnHeight = (maxLat - minLat) * scale;
  const offsetX = (width - drawnWidth) / 2;
  const offsetY = (height - drawnHeight) / 2;

  return ([lon, lat]) => [
    offsetX + (lon - minLon) * scale,
    height - offsetY - (lat - minLat) * scale
  ];
}

function ringPath(ring, project) {
  return ring.map((point, index) => {
    const [x, y] = project(point);
    return `${index === 0 ? "M" : "L"}${x.toFixed(2)},${y.toFixed(2)}`;
  }).join(" ") + " Z";
}

function geometryPath(geometry, project) {
  const polygons = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  return polygons.flatMap(polygon => polygon.map(ring => ringPath(ring, project))).join(" ");
}

function getColorScale(records) {
  const values = records.map(record => record.value).filter(Number.isFinite).sort((a, b) => a - b);
  if (!values.length) return () => "#e8ece8";
  if (values[0] === values[values.length - 1]) return () => mapPalette[2];
  return value => {
    if (!Number.isFinite(value)) return "#e8ece8";
    const position = (value - values[0]) / (values[values.length - 1] - values[0]);
    return mapPalette[Math.min(mapPalette.length - 1, Math.floor(position * mapPalette.length))];
  };
}

function formatValue(value) {
  return Number.isFinite(value)
    ? `${value.toLocaleString("tr-TR", { maximumFractionDigits: 1 })} µg/m³`
    : "Ölçüm yok";
}

function showDistrictTooltip(event, district, record) {
  const text = record
    ? `<strong>${district}</strong><span>${metricNames[mapState.metric]} ortalaması: ${formatValue(record.value)}</span><span>${record.stations} istasyon · ${record.observations.toLocaleString("tr-TR")} saat</span>`
    : `<strong>${district}</strong><span>Bu ilçe için eşleştirilmiş istasyon ölçümü yok.</span>`;
  mapTooltip.innerHTML = text;
  mapTooltip.style.display = "block";
  const bounds = mapVisual.getBoundingClientRect();
  const x = event.clientX - bounds.left;
  const y = event.clientY - bounds.top;
  mapTooltip.style.left = `${Math.max(4, Math.min(x + 12, bounds.width - mapTooltip.offsetWidth - 4))}px`;
  mapTooltip.style.top = `${Math.max(4, Math.min(y - 12, bounds.height - mapTooltip.offsetHeight - 4))}px`;
}

function selectDistrict(district) {
  mapState.selectedDistrict = district;
  document.querySelectorAll(".district-shape").forEach(shape => {
    shape.classList.toggle("selected", shape.dataset.district === district);
  });
  document.querySelectorAll("#district-rows tr").forEach(row => {
    row.classList.toggle("active", row.dataset.district === district);
  });
}

function renderMap() {
  if (!mapState.boundaries || !mapState.measurements) return;

  const rect = mapVisual.getBoundingClientRect();
  const width = Math.max(rect.width - 16, 280);
  const height = Math.max(rect.height - 16, 300);
  const features = mapState.boundaries.features;
  const projection = getProjection(features, width, height);
  const records = [...getMeasurements().values()];
  const recordByDistrict = getMeasurements();
  const colorFor = getColorScale(records);
  mapSvg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  mapSvg.replaceChildren();

  const group = createSvgElement("g", { transform: "translate(8 8)" });
  features.forEach(feature => {
    const district = feature.properties.district;
    const record = recordByDistrict.get(normalizeDistrict(district));
    const path = createSvgElement("path", {
      d: geometryPath(feature.geometry, projection),
      class: "district-shape",
      fill: colorFor(record?.value),
      tabindex: "0",
      role: "button",
      "aria-label": record
        ? `${district}: ${metricNames[mapState.metric]} ${formatValue(record.value)}`
        : `${district}: ölçüm yok`
    });
    path.dataset.district = district;
    path.addEventListener("mouseenter", event => showDistrictTooltip(event, district, record));
    path.addEventListener("mousemove", event => showDistrictTooltip(event, district, record));
    path.addEventListener("mouseleave", () => { mapTooltip.style.display = "none"; });
    path.addEventListener("focus", event => {
      const bounds = path.getBoundingClientRect();
      showDistrictTooltip({ clientX: bounds.left + bounds.width / 2, clientY: bounds.top + bounds.height / 2 }, district, record);
    });
    path.addEventListener("blur", () => { mapTooltip.style.display = "none"; });
    path.addEventListener("click", () => selectDistrict(district));
    path.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectDistrict(district);
      }
    });
    group.append(path);
  });
  mapSvg.append(group);
  if (mapState.selectedDistrict) selectDistrict(mapState.selectedDistrict);
  renderDistrictList(recordByDistrict);
  renderSummary(records);
}

function renderDistrictList(recordByDistrict) {
  const tbody = document.getElementById("district-rows");
  const districts = [...mapState.measurements.districts];
  districts.sort((a, b) => {
    const aValue = recordByDistrict.get(normalizeDistrict(a))?.value;
    const bValue = recordByDistrict.get(normalizeDistrict(b))?.value;
    if (Number.isFinite(aValue) && Number.isFinite(bValue)) return bValue - aValue;
    if (Number.isFinite(aValue)) return -1;
    if (Number.isFinite(bValue)) return 1;
    return a.localeCompare(b, "tr");
  });

  tbody.innerHTML = districts.map(district => {
    const record = recordByDistrict.get(normalizeDistrict(district));
    return `<tr data-district="${district}" class="${mapState.selectedDistrict === district ? "active" : ""}">
      <td>${district}</td>
      <td class="${record ? "value-cell" : "no-value"}">${record ? formatValue(record.value) : "—"}</td>
      <td class="station-count">${record ? record.stations : "—"}</td>
    </tr>`;
  }).join("");

  tbody.querySelectorAll("tr").forEach(row => {
    row.addEventListener("mouseenter", () => {
      mapSvg.querySelectorAll(".district-shape").forEach(shape => {
        shape.classList.toggle("selected", shape.dataset.district === row.dataset.district);
      });
    });
    row.addEventListener("mouseleave", () => selectDistrict(mapState.selectedDistrict));
    row.addEventListener("click", () => selectDistrict(row.dataset.district));
  });
}

function renderSummary(records) {
  const districtCount = records.length;
  const average = districtCount
    ? records.reduce((sum, record) => sum + record.value, 0) / districtCount
    : null;
  const yearLabel = mapState.year === "2026" ? "2026* · kısmi" : mapState.year;

  document.getElementById("measured-count").textContent = `${districtCount} / 39`;
  document.getElementById("city-average").textContent = formatValue(average);
  document.getElementById("period-label").textContent = yearLabel;
  document.getElementById("map-title").textContent = `İlçelere göre ${metricNames[mapState.metric]}`;
  document.getElementById("map-subtitle").textContent = `${yearLabel} yıllık istasyon ortalaması · µg/m³`;
  document.getElementById("rank-label").textContent = `${districtCount} ölçümlü`;
}

async function loadMapData() {
  const [boundaryResponse, measurementResponse] = await Promise.all([
    fetch("../data/geography/istanbul-districts.geojson"),
    fetch("../ibb_hava/district_annual.json")
  ]);
  if (!boundaryResponse.ok || !measurementResponse.ok) {
    throw new Error("Harita verileri yüklenemedi. Yerel web sunucusuyla yeniden deneyin.");
  }
  mapState.boundaries = await boundaryResponse.json();
  mapState.measurements = await measurementResponse.json();

  const yearSelect = document.getElementById("map-year");
  yearSelect.innerHTML = Object.keys(mapState.measurements.years)
    .sort()
    .map(year => `<option value="${year}">${year}${year === "2026" ? " (kısmi)" : ""}</option>`)
    .join("");
  yearSelect.value = mapState.year;
  renderMap();
}

document.getElementById("pollutant-select").addEventListener("change", event => {
  mapState.metric = event.target.value;
  renderMap();
});
document.getElementById("map-year").addEventListener("change", event => {
  mapState.year = event.target.value;
  renderMap();
});
window.addEventListener("resize", renderMap);

loadMapData().catch(error => {
  document.getElementById("map-visual").innerHTML = `<p class="map-error" role="alert">${error.message}</p>`;
});
