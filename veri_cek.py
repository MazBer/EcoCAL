# -*- coding: utf-8 -*-
"""
IKLIM CEZASI RADARI - Veri cekme betigi (v2)
---------------------------------------------
Donem secimi (gerekceleriyle README'ye yazin):
  * Modul 1-2 (model, SHAP, iklim cezasi): CAMS + ERA5, 2013-2026 saatlik, 5 ilce
      -> CAMS Avrupa reanalizinin basladigi 2013'ten bugune: en uzun ortak donem.
  * Modul 3 (risk haritasi - TEHLIKE): CAMS + ERA5, 2013-2025 YAZLARI (Haziran-Agustos)
      -> tek bir yaz gurultulu; 13 yazin ortalamasi "iklimsel tehlike" verir.
  * Modul 3 (MARUZIYET / KIRILGANLIK): TUIK 2025 nufus ve yas -> elle girilir
      (harita_tehlike.csv icindeki bos sutunlar).
  * Modul 1 (tesbit, gercek emisyon degisimi): IBB istasyon olcumleri 2021-2026 (ayri dosya).

Kaynaklar (Veri Kaynaklari Listesi):
  - Open-Meteo Historical Weather API (ERA5 reanalizi, Copernicus/ECMWF), CC BY 4.0
  - Open-Meteo Air Quality API (CAMS Avrupa hava kalitesi - MODEL verisi, olcum degil), CC BY 4.0
  - Open-Meteo Geocoding API (ilce merkez koordinatlari)
  - DSO Kuresel Hava Kalitesi Kilavuzu (2021) esik degerleri

Ciktilar (veri/ klasoru):
  model_saatlik.csv, model_gunluk.csv, yillik_kontrol.csv        (python veri_cek.py model)
  harita_hucreleri.csv, harita_gunluk_yazlar.csv, harita_tehlike.csv  (python veri_cek.py harita)

Kurulum : pip install requests pandas
Calistir: python veri_cek.py          (ikisi birden)
          python veri_cek.py model    (sadece model verisi - ONCE BUNU)
          python veri_cek.py harita   (sadece risk haritasi verisi)
"""
import os
import sys
import time

import pandas as pd
import requests

# ---------------------------------------------------------------- AYARLAR
KLASOR = "veri"
os.makedirs(KLASOR, exist_ok=True)

MODEL_ILK_YIL, MODEL_SON_TARIH = 2013, "2026-12-08"   # arsivde birkac gun gecikme var
HARITA_YILLARI = list(range(2013, 2026))               # tamamlanmis yazlar: 2013-2025
YAZ_BAS, YAZ_SON = "06-01", "08-31"

MODEL_ILCELERI = ["Esenyurt", "Başakşehir", "Fatih", "Sarıyer", "Kartal"]

TUM_ILCELER = [
    "Adalar", "Arnavutköy", "Ataşehir", "Avcılar", "Bağcılar", "Bahçelievler",
    "Bakırköy", "Başakşehir", "Bayrampaşa", "Beşiktaş", "Beykoz", "Beylikdüzü",
    "Beyoğlu", "Büyükçekmece", "Çatalca", "Çekmeköy", "Esenler", "Esenyurt",
    "Eyüpsultan", "Fatih", "Gaziosmanpaşa", "Güngören", "Kadıköy", "Kağıthane",
    "Kartal", "Küçükçekmece", "Maltepe", "Pendik", "Sancaktepe", "Sarıyer",
    "Silivri", "Sultanbeyli", "Sultangazi", "Şile", "Şişli", "Tuzla",
    "Ümraniye", "Üsküdar", "Zeytinburnu",
]
ALTERNATIF_AD = {"Eyüpsultan": ["Eyüpsultan", "Eyüp"], "Adalar": ["Adalar", "Büyükada"]}

# Konum aramasi basarisiz olursa kullanilacak yaklasik merkezler (gerekirse elle ekleyin)
YEDEK_KOORDINAT = {
    "Esenyurt": (41.03, 28.67), "Başakşehir": (41.10, 28.80), "Fatih": (41.01, 28.95),
    "Sarıyer": (41.17, 29.05), "Kartal": (40.89, 29.19),
}

HAVA = [
    "temperature_2m", "relative_humidity_2m", "dew_point_2m", "wind_speed_10m",
    "wind_direction_10m", "shortwave_radiation", "surface_pressure",
    "precipitation", "cloud_cover",
]
KIRLILIK = ["pm10", "pm2_5", "ozone", "nitrogen_dioxide", "dust"]

ARSIV_URL = "https://archive-api.open-meteo.com/v1/archive"
HK_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"

# DSO 2021 Kuresel Hava Kalitesi Kilavuzu (µg/m3)
DSO_O3_8SAAT = 100
DSO_PM25_24SAAT = 15
DSO_PM10_24SAAT = 45
SICAK_GUN_ESIGI = 30  # °C - takimin sectigi esik (sunumda gerekcelendirin)


# ---------------------------------------------------------------- YARDIMCI
def istek(url, params, deneme=3):
    """GET istegi; gecici hatalarda tekrar dener, parametre hatasinda (400) durur."""
    for i in range(deneme):
        try:
            r = requests.get(url, params=params, timeout=180)
            if r.status_code == 200:
                return r.json()
            print(f"    ! HTTP {r.status_code}: {r.text[:300]}")
            if r.status_code == 400:
                return None
        except requests.RequestException as e:
            print(f"    ! Baglanti hatasi ({e}) - {i + 1}. deneme")
        time.sleep(3)
    return None


def koordinat_bul(ilce):
    for ad in ALTERNATIF_AD.get(ilce, [ilce]):
        j = istek(GEO_URL, {"name": ad, "count": 10, "language": "tr", "country_code": "TR"})
        if j:
            for s in j.get("results", []):
                if s.get("admin1") in ("İstanbul", "Istanbul"):
                    return s["latitude"], s["longitude"]
    return YEDEK_KOORDINAT.get(ilce)


def hava_cek(lat, lon, bas, son):
    return istek(ARSIV_URL, {"latitude": lat, "longitude": lon, "start_date": bas,
                             "end_date": son, "timezone": "Europe/Istanbul",
                             "hourly": ",".join(HAVA), "wind_speed_unit": "ms"})


def kirlilik_cek(lat, lon, bas, son):
    """Once CAMS Avrupa (11 km); olmazsa 'auto'. Kullanilan alan kaydedilir (homojenlik kontrolu)."""
    ortak = {"latitude": lat, "longitude": lon, "start_date": bas, "end_date": son,
             "timezone": "Europe/Istanbul", "hourly": ",".join(KIRLILIK)}
    j = istek(HK_URL, {**ortak, "domains": "cams_europe"})
    if j is not None:
        return j, "cams_europe"
    print(f"    cams_europe olmadi ({bas}..{son}), domains=auto deneniyor")
    j = istek(HK_URL, {**ortak, "domains": "auto"})
    return j, ("auto" if j is not None else None)


def seri_cek(hava_lat, hava_lon, kir_lat, kir_lon, araliklar):
    """Tarih araliklarini tek tek ceker (uzun istekte zaman asimini onler), birlestirir."""
    parcalar, hucre = [], {}
    for bas, son in araliklar:
        h = hava_cek(hava_lat, hava_lon, bas, son)
        k, alan = kirlilik_cek(kir_lat, kir_lon, bas, son)
        if h is None or k is None:
            print(f"    ! {bas}..{son} ATLANDI")
            continue
        df = pd.DataFrame(h["hourly"]).merge(pd.DataFrame(k["hourly"]), on="time", how="inner")
        df["kirlilik_alani"] = alan
        parcalar.append(df)
        hucre = {"hava_hucre": f'{h["latitude"]:.3f},{h["longitude"]:.3f}',
                 "kirlilik_hucre": f'{k["latitude"]:.3f},{k["longitude"]:.3f}'}
        time.sleep(0.2)
    if not parcalar:
        return None, hucre
    return pd.concat(parcalar, ignore_index=True), hucre


def gunluk_ozet(saatlik, grup="ilce"):
    """Saatlik -> gunluk tablo + takvim degiskenleri + DSO esik bayraklari."""
    s = saatlik.copy()
    s["time"] = pd.to_datetime(s["time"])
    s = s.sort_values([grup, "time"])
    s["ozon_8s"] = s.groupby(grup)["ozone"].transform(
        lambda x: x.rolling(8, min_periods=6).mean())
    s["tarih"] = s["time"].dt.normalize()

    g = s.groupby([grup, "tarih"]).agg(
        t_max=("temperature_2m", "max"),
        t_ort=("temperature_2m", "mean"),
        t_min=("temperature_2m", "min"),
        nem_ort=("relative_humidity_2m", "mean"),
        ruzgar_ort=("wind_speed_10m", "mean"),
        ruzgar_yon_ort=("wind_direction_10m", "mean"),
        gunes_ort=("shortwave_radiation", "mean"),
        basinc_ort=("surface_pressure", "mean"),
        yagis_top=("precipitation", "sum"),
        bulut_ort=("cloud_cover", "mean"),
        ozon_8s_max=("ozon_8s", "max"),
        pm25_ort=("pm2_5", "mean"),
        pm10_ort=("pm10", "mean"),
        no2_ort=("nitrogen_dioxide", "mean"),
        toz_ort=("dust", "mean"),
        saat_sayisi=("temperature_2m", "count"),
    ).reset_index()

    # Temizlik: 18 saatten az verisi olan gunler atilir
    g = g[g["saat_sayisi"] >= 18].drop(columns="saat_sayisi")

    # Takvim degiskenleri (model icin): yil = uzun donemli emisyon trendi / urun degisimi
    g["yil"] = g["tarih"].dt.year
    g["ay"] = g["tarih"].dt.month
    g["yilin_gunu"] = g["tarih"].dt.dayofyear
    g["hafta_gunu"] = g["tarih"].dt.dayofweek
    g["yaz"] = g["ay"].isin([6, 7, 8])

    # DSO esik bayraklari ve bilesik risk kurali
    g["sicak_gun"] = g["t_max"] >= SICAK_GUN_ESIGI
    g["ozon_asim"] = g["ozon_8s_max"] > DSO_O3_8SAAT
    g["pm25_asim"] = g["pm25_ort"] > DSO_PM25_24SAAT
    g["pm10_asim"] = g["pm10_ort"] > DSO_PM10_24SAAT
    g["bilesik_risk"] = g["sicak_gun"] & g["ozon_asim"]
    return g


# ---------------------------------------------------------------- 1) MODEL VERISI
def model_verisi():
    print("=== MODEL VERISI: 5 ilce, 2013-2026 saatlik (yil yil cekiliyor) ===")
    araliklar = [(f"{y}-01-01", f"{y}-12-31") for y in range(MODEL_ILK_YIL, 2026)]
    araliklar.append(("2026-01-01", MODEL_SON_TARIH))

    tablolar, hucreler = [], []
    for ilce in MODEL_ILCELERI:
        k = koordinat_bul(ilce)
        if k is None:
            print(f"- {ilce}: koordinat yok -> ATLANDI")
            continue
        print(f"- {ilce} {k}")
        df, hucre = seri_cek(k[0], k[1], k[0], k[1], araliklar)
        if df is None:
            continue
        df.insert(0, "ilce", ilce)
        tablolar.append(df)
        hucreler.append({"ilce": ilce, "merkez_lat": k[0], "merkez_lon": k[1], **hucre})
        print(f"    {len(df)} satir")

    if not tablolar:
        print("Model verisi cekilemedi.")
        return
    model = pd.concat(tablolar, ignore_index=True)
    model.to_csv(f"{KLASOR}/model_saatlik.csv", index=False)
    gunluk = gunluk_ozet(model)
    gunluk.to_csv(f"{KLASOR}/model_gunluk.csv", index=False)
    pd.DataFrame(hucreler).to_csv(f"{KLASOR}/model_hucreleri.csv", index=False)

    # Homojenlik kontrolu: yillik ortalamalarda ani sicrama var mi? (urun degisimi belirtisi)
    kontrol = gunluk.groupby(["ilce", "yil"])[
        ["t_ort", "ozon_8s_max", "pm25_ort", "pm10_ort", "no2_ort"]].mean().round(1)
    kontrol.to_csv(f"{KLASOR}/yillik_kontrol.csv")
    print("\nYillik ortalama ozon (8s max) - ani sicrama var mi kontrol edin:")
    print(gunluk.pivot_table(index="yil", columns="ilce", values="ozon_8s_max").round(1).to_string())
    alanlar = model.groupby(model["time"].str[:4])["kirlilik_alani"].unique()
    print("\nYillara gore kullanilan CAMS alani:")
    print(alanlar.to_string())
    print("\nEksik veri orani (saatlik):")
    print(model.isna().mean().round(3).to_string())


# ---------------------------------------------------------------- 2) HARITA VERISI
def harita_verisi():
    print("\n=== HARITA: 39 ilce -> once izgara hucreleri bulunuyor ===")
    satirlar = []
    for ilce in TUM_ILCELER:
        k = koordinat_bul(ilce)
        if k is None:
            print(f"- {ilce}: koordinat yok -> ATLANDI (YEDEK_KOORDINAT'a ekleyin)")
            continue
        h = hava_cek(k[0], k[1], "2025-07-01", "2025-07-01")
        kk, _ = kirlilik_cek(k[0], k[1], "2025-07-01", "2025-07-01")
        if h is None or kk is None:
            print(f"- {ilce}: hucre bulunamadi -> ATLANDI")
            continue
        satirlar.append({
            "ilce": ilce, "merkez_lat": k[0], "merkez_lon": k[1],
            "hava_lat": h["latitude"], "hava_lon": h["longitude"],
            "kir_lat": kk["latitude"], "kir_lon": kk["longitude"],
        })
        time.sleep(0.2)
    hucre_df = pd.DataFrame(satirlar)
    hucre_df["hucre_id"] = (hucre_df["hava_lat"].round(3).astype(str) + "," +
                            hucre_df["hava_lon"].round(3).astype(str) + "|" +
                            hucre_df["kir_lat"].round(3).astype(str) + "," +
                            hucre_df["kir_lon"].round(3).astype(str))
    hucre_df.to_csv(f"{KLASOR}/harita_hucreleri.csv", index=False)

    benzersiz = hucre_df.drop_duplicates("hucre_id")
    print(f"{len(hucre_df)} ilce -> {len(benzersiz)} benzersiz hucre "
          f"(ayni hucredeki ilcelerin tehlike degeri ayni olur)")
    for hid, grup in hucre_df.groupby("hucre_id"):
        if len(grup) > 1:
            print(f"  ayni hucre: {', '.join(grup['ilce'])}")

    print(f"\n=== Yaz verisi ({HARITA_YILLARI[0]}-{HARITA_YILLARI[-1]}) benzersiz hucreler icin ===")
    araliklar = [(f"{y}-{YAZ_BAS}", f"{y}-{YAZ_SON}") for y in HARITA_YILLARI]
    parcalar = []
    for _, r in benzersiz.iterrows():
        print(f"- hucre {r['hucre_id']} (ornek ilce: {r['ilce']})")
        df, _ = seri_cek(r["hava_lat"], r["hava_lon"], r["kir_lat"], r["kir_lon"], araliklar)
        if df is None:
            continue
        df["hucre_id"] = r["hucre_id"]
        parcalar.append(df)
    if not parcalar:
        print("Harita verisi cekilemedi.")
        return

    gunluk = gunluk_ozet(pd.concat(parcalar, ignore_index=True), grup="hucre_id")
    gunluk.to_csv(f"{KLASOR}/harita_gunluk_yazlar.csv", index=False)

    # Hucre basina: her yaz kac bilesik riskli gun -> yazlarin ortalamasi ve yayilimi
    yillik = gunluk.groupby(["hucre_id", "yil"])[
        ["bilesik_risk", "sicak_gun", "ozon_asim"]].sum().reset_index()
    tehlike = yillik.groupby("hucre_id").agg(
        ort_bilesik_gun=("bilesik_risk", "mean"),
        std_bilesik_gun=("bilesik_risk", "std"),
        ort_sicak_gun=("sicak_gun", "mean"),
        ort_ozon_asim_gun=("ozon_asim", "mean"),
        yaz_sayisi=("yil", "nunique"),
    ).round(2).reset_index()

    sonuc = hucre_df.merge(tehlike, on="hucre_id", how="left")
    # TUIK 2025 verileri: bu sutunlari elle doldurun (kaynak: TUIK ADNKS 2025)
    nufus = pd.array([
        1003905,
        536797,
        351786,
        344883,
        475630])
    sonuc["nufus_2025"] = nufus
    kirilgannufusorani = pd.array([
        29.7,
        27.8,
        26.0,
        28.5,
        27.4])
    sonuc["oran_kirilgan"] = kirilgannufusorani
    sonuc.to_csv(f"{KLASOR}/harita_tehlike.csv", index=False)
    print("\nOrtalama yillik bilesik riskli gun (ilk 10):")
    print(sonuc.sort_values("ort_bilesik_gun", ascending=False)
          [["ilce", "ort_bilesik_gun", "std_bilesik_gun", "yaz_sayisi"]].head(10).to_string(index=False))


# ---------------------------------------------------------------- ANA AKIS
if __name__ == "__main__":
    secim = sys.argv[1] if len(sys.argv) > 1 else "hepsi"
    if secim in ("model", "hepsi"):
        model_verisi()
    if secim in ("harita", "hepsi"):
        harita_verisi()
    print(f"\nBitti. Dosyalar '{KLASOR}/' klasorunde.")
