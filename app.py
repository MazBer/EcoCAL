# -*- coding: utf-8 -*-
"""
IKLIM CEZASI RADARI - Istanbul | Streamlit arayuzu
Once: python model_egit.py   (sonuclar/ klasorunu uretir)
Kurulum : pip install streamlit plotly
Calistir: streamlit run app.py
"""
import json

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import shap
import streamlit as st

st.set_page_config(page_title="İklim Cezası Radarı – İstanbul", page_icon="🌡️", layout="wide")


# ---------------------------------------------------------------- YUKLEME
@st.cache_resource
def model_yukle():
    paket = joblib.load("sonuclar/model.joblib")
    paket["aciklayici"] = shap.TreeExplainer(paket["model"])
    return paket


@st.cache_data
def veri_yukle(ilce_sutunlari):
    g = pd.read_csv("veri/model_gunluk.csv", parse_dates=["tarih"])
    g["ruzgar_yon_sin"] = np.sin(np.deg2rad(g["ruzgar_yon_ort"]))
    g["ruzgar_yon_cos"] = np.cos(np.deg2rad(g["ruzgar_yon_ort"]))
    g["gun_sin"] = np.sin(2 * np.pi * g["yilin_gunu"] / 365.25)
    g["gun_cos"] = np.cos(2 * np.pi * g["yilin_gunu"] / 365.25)
    for s in ilce_sutunlari:
        g[s] = (g["ilce"] == s[len("ilce_"):]).astype(float)
    return g


def csv_oku(yol):
    try:
        return pd.read_csv(yol)
    except FileNotFoundError:
        return None


def ciz(fig):
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        ciz(fig)


P = model_yukle()
MODEL, OZ, METEO, ILCE = P["model"], P["OZ"], P["METEO"], P["ILCE"]
DSO_O3, SICAK = P["DSO_O3"], P["SICAK_ESIK"]
g = veri_yukle(tuple(ILCE))
ilceler = [s[len("ilce_"):] for s in ILCE]
g = g[g["ilce"].isin(ilceler)].dropna(subset=OZ + ["ozon_8s_max"])

ceza = csv_oku("sonuclar/iklim_cezasi.csv")
tehlike = csv_oku("sonuclar/ilce_tehlike.csv")
hucreler = csv_oku("veri/model_hucreleri.csv")
ayristirma = csv_oku("sonuclar/ayristirma.csv")
try:
    with open("sonuclar/metrikler.json", encoding="utf-8") as f:
        metrik = json.load(f)
except FileNotFoundError:
    metrik = {}

AD = {  # okunur ozellik adlari
    "t_max": "En yüksek sıcaklık", "t_ort": "Ortalama sıcaklık", "t_min": "En düşük sıcaklık",
    "nem_ort": "Nem", "ruzgar_ort": "Rüzgâr hızı", "ruzgar_yon_sin": "Rüzgâr yönü (D-B)",
    "ruzgar_yon_cos": "Rüzgâr yönü (K-G)", "gunes_ort": "Güneş ışınımı", "basinc_ort": "Basınç",
    "yagis_top": "Yağış", "bulut_ort": "Bulutluluk", "yil": "Yıl (trend / veri ürünü)",
    "gun_sin": "Mevsim", "gun_cos": "Mevsim", "hafta_gunu": "Haftanın günü",
}

# ---------------------------------------------------------------- KENAR CUBUGU
st.sidebar.title("🌡️ Senaryo")
ilce = st.sidebar.selectbox("İlçe", ilceler)
dT = st.sidebar.slider("Isınma (°C)", 0.0, 4.0, 2.0, 0.5,
                       help="Yaz günlerinin sıcaklığı bu kadar artarsa, emisyonlar aynı kalsa bile ne olur?")
dW = st.sidebar.slider("Rüzgâr değişimi (m/s)", -1.5, 1.5, 0.0, 0.25,
                       help="Daha durgun hava (eksi) kirleticilerin birikmesini kolaylaştırır.")
st.sidebar.markdown("---")
st.sidebar.caption(
    "**Bileşik riskli gün:** en yüksek sıcaklık ≥ 30 °C **ve** 8 saatlik ozon > 100 µg/m³ "
    "(DSÖ 2021 kılavuzu).\n\n**Veri:** ERA5 (meteoroloji) ve CAMS Avrupa reanalizi "
    "(model verisi, ölçüm değil) — Open-Meteo, CC BY 4.0. Dönem: 2013–2025 yazları."
)

# ---------------------------------------------------------------- SENARYO HESABI
yaz = g[(g["ilce"] == ilce) & g["yaz"] & (g["yil"] <= 2025)].copy()
p0 = MODEL.predict(yaz[OZ])
X = yaz[OZ].copy()
X[["t_max", "t_ort", "t_min"]] += dT
X["ruzgar_ort"] = (X["ruzgar_ort"] + dW).clip(lower=0)
p1 = MODEL.predict(X)
yaz["r0"] = (yaz["t_max"] >= SICAK) & (p0 > DSO_O3)
yaz["r1"] = ((yaz["t_max"] + dT) >= SICAK) & (p1 > DSO_O3)
yillik = yaz.groupby("yil")[["r0", "r1"]].sum()
taban, senaryo = yillik["r0"].mean(), yillik["r1"].mean()
ozon_artis = float(np.mean(p1 - p0))

# ---------------------------------------------------------------- BASLIK + KPI
st.title("İklim Cezası Radarı – İstanbul")
st.markdown(
    "**Isınan İstanbul, temiz hava kazanımlarını ne kadar geri alacak?** "
    "Yerel İklim Değişikliği Eylem Planı (YİDEP) için açıklanabilir yapay zekâ karar destek aracı."
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Bugünkü iklimde riskli gün / yaz", f"{taban:.1f}")
k2.metric(f"Senaryoda (+{dT:g} °C, rüzgâr {dW:+g} m/s)", f"{senaryo:.1f}",
          delta=f"{senaryo - taban:+.1f} gün", delta_color="inverse")
k3.metric("Senaryoda ortalama ozon değişimi", f"{ozon_artis:+.1f} µg/m³")
if ceza is not None and len(ceza):
    r = ceza.iloc[0]
    k4.metric("1 °C başına ozon artışı (İstanbul)", f"{r['ozon_artisi_per_C']:.2f} µg/m³",
              help=f"%95 güven aralığı: {r['ozon_artisi_per_C_alt95']:.2f} – "
                   f"{r['ozon_artisi_per_C_ust95']:.2f}")

# ---------------------------------------------------------------- GRAFIK + HARITA
c1, c2 = st.columns([3, 2])
with c1:
    st.subheader(f"{ilce}: her yaz bileşik riskli gün")
    fig = go.Figure()
    fig.add_bar(x=yillik.index, y=yillik["r0"], name="Bugünkü iklim (model)", marker_color="#8ecae6",
                text=yillik["r0"], textposition="outside")
    fig.add_bar(x=yillik.index, y=yillik["r1"], name=f"+{dT:g} °C senaryosu", marker_color="#e63946",
                text=yillik["r1"], textposition="outside")
    fig.update_layout(barmode="group", height=380, margin=dict(t=10, b=10),
                      xaxis_title="Yaz", yaxis_title="Gün sayısı", legend=dict(orientation="h", y=1.1))
    ciz(fig)

with c2:
    st.subheader("İlçe öncelik haritası")
    if hucreler is not None and tehlike is not None:
        m = hucreler.merge(tehlike, on="ilce", how="inner")
        if "risk_kisi_gun" in m and m["risk_kisi_gun"].notna().any():
            m["risk_kisi_gun"] = m["risk_kisi_gun"].fillna(0)
            boyut, renk_baslik = "risk_kisi_gun", "Kırılgan (0–14 + 65+) kişi-gün"
        else:
            m["risk_kisi_gun"] = m["ort_bilesik_gun"]
            boyut, renk_baslik = None, "Riskli gün / yaz"
        yeni_harita = hasattr(px, "scatter_map")
        harita_fn = px.scatter_map if yeni_harita else px.scatter_mapbox
        hfig = harita_fn(
            m, lat="merkez_lat", lon="merkez_lon", color="ort_bilesik_gun", size=boyut,
            size_max=40, hover_name="ilce", color_continuous_scale="OrRd", zoom=8.6,
            hover_data={"ort_bilesik_gun": ":.1f", "merkez_lat": False, "merkez_lon": False},
            labels={"ort_bilesik_gun": "Riskli gün / yaz"}, height=380)
        hfig.update_traces(marker=dict(sizemin=12))
        if yeni_harita:
            hfig.update_layout(map_style="open-street-map")
        else:
            hfig.update_layout(mapbox_style="open-street-map")
        hfig.update_layout(margin=dict(t=0, b=0, l=0, r=0))
        ciz(hfig)
        st.caption(f"Renk: 2013–2025 yazlarında ortalama bileşik riskli gün. Boyut: {renk_baslik}. "
                   "Tehlike ~10 km'lik hücrelerden; nüfus TÜİK 2025.")
    else:
        st.info("Harita için sonuclar/ilce_tehlike.csv ve veri/model_hucreleri.csv gerekli.")

# ---------------------------------------------------------------- XAI: NEDEN?
st.subheader("🔍 Neden riskli? Bir günün açıklaması (SHAP)")
ilce_g = g[g["ilce"] == ilce].sort_values("tarih")
varsayilan = ilce_g.loc[ilce_g[ilce_g["yil"] <= 2025]["ozon_8s_max"].idxmax(), "tarih"].date()
gun = st.date_input("Gün seçin", value=varsayilan,
                    min_value=ilce_g["tarih"].min().date(), max_value=ilce_g["tarih"].max().date())
satir = ilce_g[ilce_g["tarih"].dt.date == gun]
if satir.empty:
    st.warning("Bu gün için veri yok.")
else:
    sv = P["aciklayici"].shap_values(satir[OZ])[0]
    katki = pd.Series(sv, index=OZ)
    hava = katki[METEO].sum()
    gruplu = katki.drop(ILCE).groupby(lambda c: AD.get(c, c)).sum()
    gruplu["İlçe etkisi"] = katki[ILCE].sum()
    gruplu = gruplu.reindex(gruplu.abs().sort_values().index).tail(8)
    s1, s2 = st.columns([2, 3])
    with s1:
        st.metric("O günkü ozon (CAMS)", f"{satir['ozon_8s_max'].iloc[0]:.0f} µg/m³")
        st.metric("Modelin tahmini", f"{P['taban_deger'] + sv.sum():.0f} µg/m³")
        st.metric("Hava koşullarının katkısı", f"{hava:+.0f} µg/m³")
        st.caption(f"En yüksek sıcaklık {satir['t_max'].iloc[0]:.1f} °C, "
                   f"rüzgâr {satir['ruzgar_ort'].iloc[0]:.1f} m/s.")
    with s2:
        xf = go.Figure(go.Bar(x=gruplu.values, y=gruplu.index, orientation="h",
                              marker_color=["#e63946" if v > 0 else "#457b9d" for v in gruplu.values],
                              text=[f"{v:+.1f}" for v in gruplu.values], textposition="outside"))
        xf.update_layout(height=320, margin=dict(t=10, b=10),
                         xaxis_title="Ozona katkı (µg/m³) — kırmızı artırıyor, mavi azaltıyor")
        ciz(xf)

# ---------------------------------------------------------------- MODUL 1: TESHIS
if ayristirma is not None:
    st.subheader("📉 Değişimin ne kadarı hava, ne kadarı başka etken?")
    a = ayristirma[ayristirma["ilce"] == ilce].groupby("yil")[["ozon_8s_max", "havadan_arindirilmis"]].mean()
    af = go.Figure()
    af.add_scatter(x=a.index, y=a["ozon_8s_max"], mode="lines+markers", name="Gerçek (CAMS)")
    af.add_scatter(x=a.index, y=a["havadan_arindirilmis"], mode="lines+markers",
                   name="Havadan arındırılmış", line=dict(dash="dash"))
    af.update_layout(height=320, margin=dict(t=10, b=10), xaxis_title="Yıl",
                     yaxis_title="Yıllık ort. ozon (µg/m³)", legend=dict(orientation="h", y=1.12))
    ciz(af)
    st.caption("İki çizgi arasındaki fark = o yıl havanın etkisi. Arındırılmış çizgideki değişim hava "
               "dışı etkenlerdir (emisyon + CAMS veri ürünü değişimi; 2016 ve 2022 sıçramaları tüm "
               "ilçelerde eş zamanlı).")

# ---------------------------------------------------------------- ALT BILGI
with st.expander("Model ve sınırlılıklar"):
    if metrik:
        st.write(f"Gradyan artırmalı ağaç modeli · blok-yıl doğrulaması (test yılları: "
                 f"{metrik.get('test_yillari')}) · R² = {metrik.get('gb_R2')}, "
                 f"MAE = {metrik.get('gb_MAE')} µg/m³ (doğrusal model: R² = {metrik.get('dogrusal_R2')}).")
    st.markdown(
        "- Kirlilik verisi CAMS **model reanalizidir**, istasyon ölçümü değildir (~10 km çözünürlük).\n"
        "- Senaryoda emisyonlar sabit varsayılır; ağaç modelleri eğitim aralığının ötesine geçemediği "
        "için yüksek ısınma senaryoları **alt sınır** olarak okunmalıdır.\n"
        "- Sonraki adım: İBB istasyon ölçümleriyle doğrulama ve 39 ilçeye genişletme."
    )
