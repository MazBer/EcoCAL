import csv
import json
import unicodedata
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_CSV = ROOT / "ibb_hava" / "saatlik.csv"
BOUNDARIES = ROOT / "data" / "geography" / "turkey-adm2.geojson"
OUTPUT_DIR = ROOT / "data" / "geography"
AIR_OUTPUT = ROOT / "ibb_hava" / "district_annual.json"

DISTRICTS = [
    "Adalar", "Arnavutköy", "Ataşehir", "Avcılar", "Bağcılar",
    "Bahçelievler", "Bakırköy", "Başakşehir", "Bayrampaşa", "Beşiktaş",
    "Beykoz", "Beylikdüzü", "Beyoğlu", "Büyükçekmece", "Çatalca",
    "Çekmeköy", "Esenler", "Esenyurt", "Eyüpsultan", "Fatih",
    "Gaziosmanpaşa", "Güngören", "Kadıköy", "Kağıthane", "Kartal",
    "Küçükçekmece", "Maltepe", "Pendik", "Sancaktepe", "Sarıyer",
    "Şile", "Silivri", "Şişli", "Sultanbeyli", "Sultangazi", "Tuzla",
    "Ümraniye", "Üsküdar", "Zeytinburnu",
]

STATION_DISTRICT = {
    "Aksaray": "Fatih",
    "Alibeyköy": "Eyüpsultan",
    "Arnavutköy": "Arnavutköy",
    "Avcılar": "Avcılar",
    "Bağcılar": "Bağcılar",
    "Beylikdüzü": "Beylikdüzü",
    "Beşiktaş": "Beşiktaş",
    "Büyükada": "Adalar",
    "Esenler": "Esenler",
    "Kadıköy": "Kadıköy",
    "Kandilli 1": "Üsküdar",
    "Kartal": "Kartal",
    "Kağıthane 1": "Kağıthane",
    "Kumköy": "Sarıyer",
    "Maslak": "Sarıyer",
    "Sancaktepe": "Sancaktepe",
    "Sarıyer": "Sarıyer",
    "Selimiye": "Üsküdar",
    "Sultangazi 1": "Sultangazi",
    "Sultangazi 2": "Sultangazi",
    "Sultangazi 3": "Sultangazi",
    "Tuzla": "Tuzla",
    "Yenibosna": "Bahçelievler",
    "Çatladıkapı": "Fatih",
    "Ümraniye 1": "Ümraniye",
    "Üsküdar 1": "Üsküdar",
}

POLLUTANTS = {"PM10": "pm10", "O3": "o3", "NO2": "no2"}


def normalize_name(value):
    value = value.translate(str.maketrans({"ı": "i", "İ": "i"})).casefold()
    return "".join(
        char for char in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(char)
    )


def reduce_coordinates(value):
    if isinstance(value, list) and value and isinstance(value[0], (int, float)):
        return [round(value[0], 5), round(value[1], 5)]
    return [reduce_coordinates(item) for item in value]


def build_boundaries():
    source = json.loads(BOUNDARIES.read_text(encoding="utf-8"))
    wanted = {normalize_name(name): name for name in DISTRICTS}
    wanted[normalize_name("Prince Islands")] = "Adalar"
    features = []

    for feature in source["features"]:
        name = feature.get("properties", {}).get("shapeName", "")
        district = wanted.get(normalize_name(name))
        if district is None:
            continue
        features.append({
            "type": "Feature",
            "properties": {"district": district},
            "geometry": {
                "type": feature["geometry"]["type"],
                "coordinates": reduce_coordinates(feature["geometry"]["coordinates"]),
            },
        })

    found = {feature["properties"]["district"] for feature in features}
    missing = sorted(set(DISTRICTS) - found)
    if missing:
        raise ValueError(f"Missing district boundary geometries: {', '.join(missing)}")

    output = {"type": "FeatureCollection", "features": features}
    (OUTPUT_DIR / "istanbul-districts.geojson").write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )


def build_air_quality():
    station_totals = defaultdict(lambda: [0.0, 0])

    with SOURCE_CSV.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            station = row["istasyon"].strip()
            district = STATION_DISTRICT.get(station)
            if not district:
                continue
            year = int(row["zaman"][:4])

            for source_field, key in POLLUTANTS.items():
                try:
                    value = float(row[source_field])
                except (TypeError, ValueError):
                    continue
                if value < 0:
                    continue
                group = (year, district, station, key)
                station_totals[group][0] += value
                station_totals[group][1] += 1

    district_totals = defaultdict(lambda: [0.0, 0, 0])
    for (year, district, station, key), (total, count) in station_totals.items():
        if not count:
            continue
        aggregate = district_totals[(year, district, key)]
        aggregate[0] += total / count
        aggregate[1] += 1
        aggregate[2] += count

    years = defaultdict(list)
    for (year, district, key), (total, station_count, observation_count) in district_totals.items():
        years[year].append({
            "district": district,
            "metric": key,
            "value": round(total / station_count, 2),
            "stations": station_count,
            "observations": observation_count,
        })

    output = {
        "source": "İBB hava kalitesi saatlik ölçümleri",
        "source_file": "ibb_hava/saatlik.csv",
        "frequency": "hourly",
        "aggregation": "Her istasyonun yıllık saatlik ortalaması; ilçe içindeki istasyon ortalamalarının eşit ağırlıklı ortalaması",
        "station_mapping": STATION_DISTRICT,
        "excluded_station_names": ["D-100", "Mobil"],
        "partial_years": {"2026": "2026-12-14 tarihine kadar; yıl tamamlanmamış"},
        "years": {
            str(year): sorted(records, key=lambda record: (record["district"], record["metric"]))
            for year, records in sorted(years.items())
        },
        "districts": DISTRICTS,
    }
    AIR_OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    build_boundaries()
    build_air_quality()
