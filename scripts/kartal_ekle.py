# -*- coding: utf-8 -*-
"""
Eksik ilceyi (Kartal) indirip mevcut veri/model_saatlik.csv ve model_gunluk.csv'ye ekler.
veri_cek.py ile AYNI klasorde olmali (onun fonksiyonlarini kullanir).
Calistir: python scripts/kartal_ekle.py
"""
import pandas as pd

import veri_cek as v

ILCE = "Kartal"

araliklar = [(f"{y}-01-01", f"{y}-12-31") for y in range(v.MODEL_ILK_YIL, 2026)]
araliklar.append(("2026-01-01", v.MODEL_SON_TARIH))

k = v.koordinat_bul(ILCE)
print(f"- {ILCE} {k}")
df, hucre = v.seri_cek(k[0], k[1], k[0], k[1], araliklar)
if df is None:
    raise SystemExit("Veri cekilemedi (kota hala dolu olabilir: baska internete gecin).")

yillar = sorted(df["time"].str[:4].unique())
print(f"    {len(df)} satir, yillar: {yillar[0]}-{yillar[-1]} ({len(yillar)} yil)")
if len(yillar) < len(araliklar):
    print("    ! Bazi yillar eksik - yukaridaki hata mesajlarina bakin")
df.insert(0, "ilce", ILCE)

# Mevcut dosyaya ekle (eski yarim Kartal satirlari silinir)
saatlik = pd.read_csv(f"{v.KLASOR}/model_saatlik.csv")
saatlik = saatlik[saatlik["ilce"] != ILCE]
saatlik = pd.concat([saatlik, df], ignore_index=True)
saatlik.to_csv(f"{v.KLASOR}/model_saatlik.csv", index=False)
v.gunluk_ozet(saatlik).to_csv(f"{v.KLASOR}/model_gunluk.csv", index=False)

hucre_yolu = f"{v.KLASOR}/model_hucreleri.csv"
try:
    h = pd.read_csv(hucre_yolu)
    h = h[h["ilce"] != ILCE]
except FileNotFoundError:
    h = pd.DataFrame()
h = pd.concat([h, pd.DataFrame([{"ilce": ILCE, "merkez_lat": k[0], "merkez_lon": k[1], **hucre}])],
              ignore_index=True)
h.to_csv(hucre_yolu, index=False)

print("\nIlce basina satir sayisi:")
print(saatlik.groupby("ilce").size().to_string())
print("\nBitti. Simdi: python scripts/build_ozone_climate_projection.py")
