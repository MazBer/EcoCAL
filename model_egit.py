# -*- coding: utf-8 -*-
"""
IKLIM CEZASI RADARI - Model egitimi, SHAP ayristirmasi ve iklim cezasi simulasyonu
-------------------------------------------------------------------------------------
Girdi : veri/model_gunluk.csv  (veri_cek.py model ciktisi)
Cikti : sonuclar/ klasoru
   metrikler.json            : test basarisi (R2, MAE) + bilesik risk dogrulugu
   1_sicaklik_ozon.png       : Grafik 1 - sicaklik vs ozon (yaz), DSO cizgisi
   2_bilesik_gun_yillik.png  : Grafik 2 - her yaz bilesik riskli gun sayisi
   3_shap_ozet.png           : SHAP - modeli en cok ne etkiliyor
   4_hava_payi_yillik.png    : Modul 1 - gercek ozon vs havadan arindirilmis ozon
   5_iklim_cezasi.png        : Modul 2 - +1/+2/+3 °C'de ek riskli gun (guven araligi ile)
   iklim_cezasi.csv, ayristirma.csv, ilce_tehlike.csv, model.joblib (arayuz icin)

Kurulum : pip install pandas numpy scikit-learn shap matplotlib joblib
Calistir: python model_egit.py
"""
import json
import os

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, precision_score, r2_score, recall_score

# Dosyalar her zaman bu kodun bulundugu klasore yazilir / oradan okunur
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- AYARLAR
VERI = "veri/model_gunluk.csv"
CIKTI = "sonuclar"
os.makedirs(CIKTI, exist_ok=True)

HEDEF = "ozon_8s_max"          # gunluk en yuksek 8 saatlik ortalama ozon (µg/m3)
DSO_O3 = 100                   # DSO 2021 kilavuzu
SICAK_ESIK = 30                # °C
# Test = butun olarak disarida tutulan YILLAR (blok-yil dogrulamasi).
# Neden ileri-zaman ayirmasi degil? Yillik kontrol tablosu 2016 ve 2022'de TUM ilcelerde
# ayni anda seviye sicramasi gosterdi (CAMS urun degisimi belirtisi). Agac modeli 'yil'
# degiskenini egitim araliginin disina tasiyamadigi icin 2023+ testi haksiz olurdu.
# Her donemden bir yil test edilir; komsu gunler ayni yilda kaldigi icin sizinti olmaz.
TEST_YILLARI = [2015, 2019, 2024]
DELTA_T = [1, 2, 3]            # iklim senaryolari (°C)
B = 1000                       # bootstrap tekrar sayisi
SICAKLIKLAR = ["t_max", "t_ort", "t_min"]

# ---------------------------------------------------------------- TUIK 2025 (ELLE GIRIN)
# Kaynak: TUIK ADNKS 2025. Her ilce icin iki sayi:
#   "nufus"   : toplam nufus (kisi)
#   "kirilgan": 0-14 yas + 65 yas ustu BIRLIKTE.
#               KISI SAYISI yazabilirsiniz (orn. 310000) ya da YUZDE (orn. 28.4).
#               100'den kucuk yazilan deger yuzde olarak kabul edilir.
# Bilmediginiz ilceyi None birakin; model egitimi bu tablodan ETKILENMEZ.
TUIK = {
    "Esenyurt":   {"nufus": 1003905, "kirilgan": 29.7},
    "Başakşehir": {"nufus": 536797,  "kirilgan": 27.8},
    "Fatih":      {"nufus": 351786,  "kirilgan": 26.0},
    "Sarıyer":    {"nufus": 344883,  "kirilgan": 28.5},
    "Kartal":     {"nufus": 475630,  "kirilgan": 27.4},
}

# ---------------------------------------------------------------- VERI
g = pd.read_csv(VERI, parse_dates=["tarih"])

# Eksik ilceleri ayikla (yillarin en az %80'i olmali) -> 429 hatasiyla yarim kalan Kartal cikar
yil_sayisi = g.groupby("ilce")["yil"].nunique()
tam_ilceler = yil_sayisi[yil_sayisi >= 0.8 * yil_sayisi.max()].index.tolist()
dislanan = sorted(set(g["ilce"]) - set(tam_ilceler))
print("Kullanilan ilceler:", tam_ilceler, "| Dislanan (eksik):", dislanan)
g = g[g["ilce"].isin(tam_ilceler)].copy()

# Ozellik muhendisligi (yon ve mevsim donguseldir -> sin/cos)
g["ruzgar_yon_sin"] = np.sin(np.deg2rad(g["ruzgar_yon_ort"]))
g["ruzgar_yon_cos"] = np.cos(np.deg2rad(g["ruzgar_yon_ort"]))
g["gun_sin"] = np.sin(2 * np.pi * g["yilin_gunu"] / 365.25)
g["gun_cos"] = np.cos(2 * np.pi * g["yilin_gunu"] / 365.25)
ilce_kukla = pd.get_dummies(g["ilce"], prefix="ilce", dtype=float)
g = pd.concat([g, ilce_kukla], axis=1)

METEO = ["t_max", "t_ort", "t_min", "nem_ort", "ruzgar_ort", "ruzgar_yon_sin",
         "ruzgar_yon_cos", "gunes_ort", "basinc_ort", "yagis_top", "bulut_ort"]
TAKVIM = ["yil", "gun_sin", "gun_cos", "hafta_gunu"]   # yil = emisyon trendi / urun degisimi
ILCE = list(ilce_kukla.columns)
OZ = METEO + TAKVIM + ILCE
# Not: kirleticiler (NO2, PM) bilerek ozellik DEGIL -> model yalnizca hava + takvimden ogrenir

g = g.dropna(subset=OZ + [HEDEF]).reset_index(drop=True)
egit = g[~g["yil"].isin(TEST_YILLARI)]
test = g[g["yil"].isin(TEST_YILLARI)]
print(f"Egitim: {len(egit)} gun | Test: {len(test)} gun (test yillari: {TEST_YILLARI})")

# ---------------------------------------------------------------- MODEL
model = GradientBoostingRegressor(n_estimators=400, max_depth=4, learning_rate=0.05,
                                  subsample=0.8, random_state=42)
model.fit(egit[OZ], egit[HEDEF])
tahmin = model.predict(test[OZ])

# Karsilastirma icin basit dogrusal model (YZ'nin katkisini gostermek icin)
lin = LinearRegression().fit(egit[OZ], egit[HEDEF])
lin_tahmin = lin.predict(test[OZ])

# Bilesik risk kurali modelle uygulaninca ne kadar dogru?
gercek_risk = (test["t_max"] >= SICAK_ESIK) & (test[HEDEF] > DSO_O3)
tahmin_risk = (test["t_max"] >= SICAK_ESIK) & (tahmin > DSO_O3)

metrik = {
    "ilceler": tam_ilceler,
    "dislanan_ilceler": dislanan,
    "dogrulama": "blok-yil (test yillari tamamen disarida)",
    "test_yillari": TEST_YILLARI,
    "gb_R2": round(r2_score(test[HEDEF], tahmin), 3),
    "gb_MAE": round(mean_absolute_error(test[HEDEF], tahmin), 2),
    "dogrusal_R2": round(r2_score(test[HEDEF], lin_tahmin), 3),
    "dogrusal_MAE": round(mean_absolute_error(test[HEDEF], lin_tahmin), 2),
    "bilesik_risk_test_gun_sayisi": int(gercek_risk.sum()),
    "bilesik_risk_kesinlik": round(precision_score(gercek_risk, tahmin_risk, zero_division=0), 3),
    "bilesik_risk_duyarlilik": round(recall_score(gercek_risk, tahmin_risk, zero_division=0), 3),
}

# ---------------------------------------------------------------- GRAFIK 1-2 (MBC)
yaz = g[g["yaz"] & (g["yil"] <= 2025)].copy()

plt.figure(figsize=(7, 5))
plt.scatter(yaz["t_max"], yaz[HEDEF], s=4, alpha=0.3)
plt.axhline(DSO_O3, color="red", ls="--", label=f"DSÖ sınırı ({DSO_O3} µg/m³)")
plt.axvline(SICAK_ESIK, color="orange", ls=":", label=f"Sıcak gün ({SICAK_ESIK} °C)")
plt.xlabel("Günlük en yüksek sıcaklık (°C)")
plt.ylabel("Ozon, 8 saatlik ort. en yüksek (µg/m³)")
plt.title(f"Sıcaklık arttıkça ozon artıyor (yazlar 2013–2025, {len(tam_ilceler)} ilçe)")
plt.legend()
plt.tight_layout()
plt.savefig(f"{CIKTI}/1_sicaklik_ozon.png", dpi=150)
plt.close()

yillik_gercek = yaz.groupby(["ilce", "yil"])["bilesik_risk"].sum().groupby("yil").mean()
plt.figure(figsize=(8, 4.5))
plt.bar(yillik_gercek.index, yillik_gercek.values)
for x, y in zip(yillik_gercek.index, yillik_gercek.values):
    plt.text(x, y, f"{y:.0f}", ha="center", va="bottom", fontsize=8)
plt.xlabel("Yıl")
plt.ylabel("Bileşik riskli gün (ilçe ortalaması)")
plt.title("Her yaz kaç gün hem sıcak (≥30 °C) hem ozonlu (>100 µg/m³)?")
plt.tight_layout()
plt.savefig(f"{CIKTI}/2_bilesik_gun_yillik.png", dpi=150)
plt.close()

# ---------------------------------------------------------------- SHAP (XAI)
print("SHAP hesaplaniyor...")
aciklayici = shap.TreeExplainer(model)
sv = aciklayici.shap_values(g[OZ])
taban_deger = float(np.ravel(aciklayici.expected_value)[0])

ornek = np.random.default_rng(0).choice(len(g), size=min(3000, len(g)), replace=False)
shap.summary_plot(sv[ornek], g[OZ].iloc[ornek], show=False, max_display=15)
plt.title("Ozonu en çok etkileyen etkenler (SHAP)")
plt.tight_layout()
plt.savefig(f"{CIKTI}/3_shap_ozet.png", dpi=150, bbox_inches="tight")
plt.close()

# Modul 1 - ayristirma: ozon = taban + HAVA katkisi + (takvim/ilce/trend) katkisi
meteo_idx = [OZ.index(c) for c in METEO]
g["hava_katkisi"] = sv[:, meteo_idx].sum(axis=1)
g["hava_disi_katki"] = sv.sum(axis=1) - g["hava_katkisi"]
g["model_tahmini"] = taban_deger + sv.sum(axis=1)
g["havadan_arindirilmis"] = g[HEDEF] - g["hava_katkisi"]
g[["ilce", "tarih", "yil", HEDEF, "model_tahmini", "hava_katkisi", "hava_disi_katki",
   "havadan_arindirilmis"]].to_csv(f"{CIKTI}/ayristirma.csv", index=False)

yillik = g.groupby("yil")[[HEDEF, "havadan_arindirilmis"]].mean()
plt.figure(figsize=(8, 4.5))
plt.plot(yillik.index, yillik[HEDEF], "o-", label="Gerçek (CAMS)")
plt.plot(yillik.index, yillik["havadan_arindirilmis"], "s--", label="Havadan arındırılmış")
plt.xlabel("Yıl")
plt.ylabel("Ozon, yıllık ort. (µg/m³)")
plt.title("Değişimin ne kadarı hava, ne kadarı gerçek? (SHAP ayrıştırması)")
plt.legend()
plt.tight_layout()
plt.savefig(f"{CIKTI}/4_hava_payi_yillik.png", dpi=150)
plt.close()

# ---------------------------------------------------------------- MODUL 2: IKLIM CEZASI
print("Iklim cezasi simulasyonu...")
rng = np.random.default_rng(42)
yaz = g[g["yaz"] & (g["yil"] <= 2025)].copy()
p0 = model.predict(yaz[OZ])
yaz["r_0"] = (yaz["t_max"] >= SICAK_ESIK) & (p0 > DSO_O3)

satirlar = []
for d in DELTA_T:
    X = yaz[OZ].copy()
    X[SICAKLIKLAR] = X[SICAKLIKLAR] + d
    pd_ = model.predict(X)
    yaz[f"r_{d}"] = ((yaz["t_max"] + d) >= SICAK_ESIK) & (pd_ > DSO_O3)

    # Katsayi: 1 °C basina ozon artisi (gunler uzerinden bootstrap)
    fark_gun = (pd_ - p0) / d
    boot_k = [rng.choice(fark_gun, len(fark_gun)).mean() for _ in range(B)]

    # Ek riskli gun / yaz (yazlar uzerinden bootstrap -> iklimsel degiskenlik)
    yazlik = yaz.groupby(["ilce", "yil"])[["r_0", f"r_{d}"]].sum().groupby("yil").mean()
    fark_yaz = (yazlik[f"r_{d}"] - yazlik["r_0"]).values
    boot_g = [rng.choice(fark_yaz, len(fark_yaz)).mean() for _ in range(B)]

    satirlar.append({
        "senaryo_C": d,
        "ozon_artisi_per_C": round(float(np.mean(fark_gun)), 2),
        "ozon_artisi_per_C_alt95": round(float(np.percentile(boot_k, 2.5)), 2),
        "ozon_artisi_per_C_ust95": round(float(np.percentile(boot_k, 97.5)), 2),
        "taban_riskli_gun_yaz": round(float(yazlik["r_0"].mean()), 1),
        "ek_riskli_gun_yaz": round(float(np.mean(fark_yaz)), 1),
        "ek_gun_alt95": round(float(np.percentile(boot_g, 2.5)), 1),
        "ek_gun_ust95": round(float(np.percentile(boot_g, 97.5)), 1),
    })

ceza = pd.DataFrame(satirlar)
ceza.to_csv(f"{CIKTI}/iklim_cezasi.csv", index=False)

plt.figure(figsize=(7, 4.5))
hata = [ceza["ek_riskli_gun_yaz"] - ceza["ek_gun_alt95"],
        ceza["ek_gun_ust95"] - ceza["ek_riskli_gun_yaz"]]
plt.bar([f"+{d} °C" for d in ceza["senaryo_C"]], ceza["ek_riskli_gun_yaz"],
        yerr=hata, capsize=6, color=["#f4a261", "#e76f51", "#9d0208"])
for i, v in enumerate(ceza["ek_riskli_gun_yaz"]):
    plt.text(i, v, f"+{v:.1f}", ha="center", va="bottom")
plt.ylabel("Her yaz EK bileşik riskli gün")
plt.title("İklim cezası: emisyon aynı kalsa bile ısınma ne getirir?\n(çubuk: %95 güven aralığı)")
plt.tight_layout()
plt.savefig(f"{CIKTI}/5_iklim_cezasi.png", dpi=150)
plt.close()

# ---------------------------------------------------------------- MODUL 3: ILCE TEHLIKESI
tehlike = (g[g["yaz"] & (g["yil"] <= 2025)]
           .groupby(["ilce", "yil"])["bilesik_risk"].sum()
           .groupby("ilce").agg(ort_bilesik_gun="mean", std_bilesik_gun="std")
           .round(2).reset_index())
def kirilgan_kisi(ilce):
    t = TUIK.get(ilce, {})
    n, k = t.get("nufus"), t.get("kirilgan")
    if k is None:
        return np.nan
    if k <= 100:                       # yuzde girilmis
        return n * k / 100 if n is not None else np.nan
    return float(k)                    # kisi sayisi girilmis


tehlike["nufus_2025"] = [TUIK.get(i, {}).get("nufus") for i in tehlike["ilce"]]
tehlike["kirilgan_nufus"] = [kirilgan_kisi(i) for i in tehlike["ilce"]]
# Risk = tehlike (riskli gun/yaz) x maruziyet ve kirilganlik (0-14 + 65+ kisi) -> "kirilgan kisi-gun"
tehlike["risk_kisi_gun"] = (tehlike["ort_bilesik_gun"] * tehlike["kirilgan_nufus"]).round(0)
tehlike.to_csv(f"{CIKTI}/ilce_tehlike.csv", index=False)

# ---------------------------------------------------------------- KAYDET
joblib.dump({"model": model, "OZ": OZ, "METEO": METEO, "ILCE": ILCE,
             "taban_deger": taban_deger, "DSO_O3": DSO_O3, "SICAK_ESIK": SICAK_ESIK},
            f"{CIKTI}/model.joblib")
with open(f"{CIKTI}/metrikler.json", "w", encoding="utf-8") as f:
    json.dump(metrik, f, ensure_ascii=False, indent=2)

print("\n=== METRIKLER ===")
print(json.dumps(metrik, ensure_ascii=False, indent=2))
print("\n=== IKLIM CEZASI ===")
print(ceza.to_string(index=False))
print("\n=== ILCE TEHLIKESI (yaz basina ort. bilesik riskli gun) ===")
print(tehlike[["ilce", "ort_bilesik_gun", "std_bilesik_gun", "kirilgan_nufus", "risk_kisi_gun"]]
      .sort_values("risk_kisi_gun", ascending=False).to_string(index=False))
print(f"\nBitti. Grafikler ve dosyalar '{CIKTI}/' klasorunde.")
