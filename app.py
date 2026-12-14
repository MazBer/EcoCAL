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

import os
import sys

# Dosyalar her zaman bu kodun bulundugu klasorden okunur
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# PyCharm Run dugmesiyle calistirilirsa Streamlit'i kendisi baslatir
TEMA = ['[theme]', 'base = "light"', 'primaryColor = "#1d7151"', 'backgroundColor = "#eef1ec"',
        'secondaryBackgroundColor = "#fbfcf9"', 'textColor = "#17221d"']
try:  # acik temayi kalici yap (koyu sistem temasinda yazilar kaybolmasin)
    os.makedirs(".streamlit", exist_ok=True)
    with open(".streamlit/config.toml", "w", encoding="utf-8") as f:
        f.write("\n".join(TEMA) + "\n")
except OSError:
    pass

if __name__ == "__main__" and not st.runtime.exists():
    from streamlit.web import cli
    sys.argv = ["streamlit", "run", os.path.abspath(__file__),
                "--theme.base", "light", "--theme.primaryColor", "#1d7151",
                "--theme.backgroundColor", "#eef1ec", "--theme.secondaryBackgroundColor", "#fbfcf9",
                "--theme.textColor", "#17221d"]
    sys.exit(cli.main())

st.set_page_config(page_title="EcoCAL – İklim Cezası Radarı", page_icon="🌿", layout="wide")

st.markdown("""<style>
.stApp {background:#eef1ec;}
[data-testid="stSidebar"] {background:#0d1f17;}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] label, [data-testid="stSidebar"] span:not([data-baseweb] span),
[data-testid="stSidebar"] small, [data-testid="stSidebar"] strong {color:#dce7df !important;}
h1, h2, h3 {font-family: Georgia, "Times New Roman", serif !important; color:#17221d;}
[data-testid="stMetric"] {background:#fbfcf9; border:1px solid #dde3dc; border-radius:10px; padding:12px 14px;}
.eyebrow {color:#87918b; font-size:11px; font-weight:800; letter-spacing:1.2px; margin:0;}
.kart {background:#fbfcf9; border:1px solid #dde3dc; border-radius:10px; padding:14px 16px; height:100%;}
.kart b {color:#1d7151;}
.kart {color:#17221d;}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3,
[data-testid="stMain"] p, [data-testid="stMain"] li,
[data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] {color:#17221d !important;}
[data-testid="stCaptionContainer"] * {color:#5f6b64 !important;}
</style>""", unsafe_allow_html=True)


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
def json_oku(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


metrik = json_oku("sonuclar/metrikler.json") or {}
ibb = json_oku("ibb_hava/annual_2021_2026.json")          # IBB istasyon olcumleri (yillik)
bayes = json_oku("data/ozone_climate_projection.json")    # Bayesyen regresyon modeli

AD = {  # okunur ozellik adlari
    "t_max": "En yüksek sıcaklık", "t_ort": "Ortalama sıcaklık", "t_min": "En düşük sıcaklık",
    "nem_ort": "Nem", "ruzgar_ort": "Rüzgâr hızı", "ruzgar_yon_sin": "Rüzgâr yönü (D-B)",
    "ruzgar_yon_cos": "Rüzgâr yönü (K-G)", "gunes_ort": "Güneş ışınımı", "basinc_ort": "Basınç",
    "yagis_top": "Yağış", "bulut_ort": "Bulutluluk", "yil": "Yıl (trend / veri ürünü)",
    "gun_sin": "Mevsim", "gun_cos": "Mevsim", "hafta_gunu": "Haftanın günü",
}

# ---------------------------------------------------------------- KENAR CUBUGU
st.sidebar.markdown("## 🌿 EcoCAL\n<small>İstanbul çevre verileri</small>", unsafe_allow_html=True)
st.sidebar.markdown("---")
st.sidebar.markdown("### Senaryo")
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
YAZ_TUM = g[g["yaz"] & (g["yil"] <= 2025)].copy()
P0_TUM = MODEL.predict(YAZ_TUM[OZ])          # bugunku iklim (model)


def senaryo_hesapla(veri, p0, dt, dw):
    """Sicaklik +dt, ruzgar +dw: gunluk ozon tahmini ve bilesik risk bayraklari."""
    X = veri[OZ].copy()
    X[["t_max", "t_ort", "t_min"]] += dt
    X["ruzgar_ort"] = (X["ruzgar_ort"] + dw).clip(lower=0)
    p1 = MODEL.predict(X) if (dt or dw) else p0
    r0 = (veri["t_max"] >= SICAK) & (p0 > DSO_O3)
    r1 = ((veri["t_max"] + dt) >= SICAK) & (p1 > DSO_O3)
    return p1, r0, r1


p1_tum, r0_tum, r1_tum = senaryo_hesapla(YAZ_TUM, P0_TUM, dT, dW)
YAZ_TUM["r0"], YAZ_TUM["r1"], YAZ_TUM["p0"], YAZ_TUM["p1"] = r0_tum, r1_tum, P0_TUM, p1_tum
ilce_ozet = (YAZ_TUM.groupby(["ilce", "yil"])[["r0", "r1"]].sum()
             .groupby("ilce").mean().rename(columns={"r0": "bugun", "r1": "senaryo"}).reset_index())
yaz = YAZ_TUM[YAZ_TUM["ilce"] == ilce]
yillik = yaz.groupby("yil")[["r0", "r1"]].sum()
taban, senaryo = yillik["r0"].mean(), yillik["r1"].mean()
ozon_artis = float(np.mean(yaz["p1"] - yaz["p0"]))

# ---------------------------------------------------------------- BASLIK + KPI
st.markdown('<p class="eyebrow">VERİ ANALİZ PANELİ · YAPAY ZEKÂ KARAR DESTEK</p>', unsafe_allow_html=True)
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
        m = hucreler.merge(tehlike, on="ilce", how="inner").merge(ilce_ozet, on="ilce", how="inner")
        kirilgan_var = "kirilgan_nufus" in m and m["kirilgan_nufus"].notna().any()
        if kirilgan_var:
            m["risk_kisi_gun"] = (m["senaryo"] * m["kirilgan_nufus"].fillna(0)).round(0)
            boyut, boyut_ad = "risk_kisi_gun", "kırılgan (0–14 + 65+) kişi-gün"
        else:
            m["risk_kisi_gun"] = m["senaryo"]
            boyut, boyut_ad = None, "—"
        yeni_harita = hasattr(px, "scatter_map")
        harita_fn = px.scatter_map if yeni_harita else px.scatter_mapbox
        hfig = harita_fn(
            m, lat="merkez_lat", lon="merkez_lon", color="senaryo", size=boyut,
            size_max=45, hover_name="ilce", color_continuous_scale="OrRd", zoom=8.6,
            center={"lat": 41.05, "lon": 28.93},
            range_color=(0, max(1.0, float(ilce_ozet[["bugun", "senaryo"]].values.max()))),
            hover_data={"bugun": ":.1f", "senaryo": ":.1f", "risk_kisi_gun": ":,.0f",
                        "merkez_lat": False, "merkez_lon": False},
            labels={"senaryo": "Riskli gün/yaz (senaryo)", "bugun": "Bugünkü iklim",
                    "risk_kisi_gun": "Kırılgan kişi-gün"}, height=380)
        hfig.update_traces(marker=dict(sizemin=14))
        if yeni_harita:
            hfig.update_layout(map_style="open-street-map")
        else:
            hfig.update_layout(mapbox_style="open-street-map")
        hfig.update_layout(margin=dict(t=0, b=0, l=0, r=0))
        ciz(hfig)
        st.caption(f"Renk: +{dT:g} °C / rüzgâr {dW:+g} m/s senaryosunda yaz başına bileşik riskli gün. "
                   f"Boyut: {boyut_ad}. Tehlike ~10 km'lik hücrelerden; nüfus TÜİK 2025.")
        if kirilgan_var:
            sira = m.sort_values("risk_kisi_gun", ascending=False)[["ilce", "bugun", "senaryo", "risk_kisi_gun"]]
            sira.columns = ["İlçe", "Riskli gün (bugün)", "Riskli gün (senaryo)", "Kırılgan kişi-gün"]
            st.dataframe(sira.round(1), hide_index=True)
    else:
        st.info("Harita için sonuclar/ilce_tehlike.csv ve veri/model_hucreleri.csv gerekli.")

# ---------------------------------------------------------------- MODUL 2: ISINMA EGRISI
st.subheader("🌡️ İklim cezası eğrisi: ısındıkça riskli gün nasıl artıyor?")
adimlar = np.arange(0, 4.01, 0.5)
egri = []
for d in adimlar:
    _, r0x, r1x = senaryo_hesapla(YAZ_TUM, P0_TUM, float(d), dW)
    t = YAZ_TUM[["ilce", "yil"]].assign(r0=r0x.values, r1=r1x.values)
    ort = t.groupby(["ilce", "yil"])[["r0", "r1"]].sum().groupby("ilce").mean()
    egri.append({"dT": d, "Seçili ilçe": ort.loc[ilce, "r1"] - ort.loc[ilce, "r0"],
                 "5 ilçe ortalaması": (ort["r1"] - ort["r0"]).mean()})
egri = pd.DataFrame(egri)
ef = go.Figure()
ef.add_scatter(x=egri["dT"], y=egri["Seçili ilçe"], mode="lines+markers", name=ilce,
               line=dict(color="#e63946", width=3))
ef.add_scatter(x=egri["dT"], y=egri["5 ilçe ortalaması"], mode="lines", name="5 ilçe ortalaması",
               line=dict(color="#1d7151", dash="dash"))
ef.add_vline(x=dT, line_dash="dot", line_color="#555",
             annotation_text=f"seçili: +{dT:g} °C", annotation_position="top left")
ef.update_layout(height=320, margin=dict(t=10, b=10), xaxis_title="Isınma (°C)",
                 yaxis_title="Her yaz EK riskli gün", legend=dict(orientation="h", y=1.12))
ciz(ef)
st.caption(f"Emisyonlar sabitken yalnızca sıcaklık (ve seçilirse rüzgâr: {dW:+g} m/s) değiştiğinde "
           "her yaz eklenen bileşik riskli gün. Ağaç modelleri eğitim aralığının ötesine geçemediği "
           "için yüksek ısınma değerleri alt sınırdır.")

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

# ---------------------------------------------------------------- IKI BAGIMSIZ MODEL
if bayes and ceza is not None and len(ceza):
    st.subheader("🔁 Sağlamlık kontrolü: iki bağımsız yöntem aynı sonucu veriyor mu?")
    te = bayes["temperatureEffect"]
    b1, b2, b3 = st.columns(3)
    b1.metric("Gradyan artırma + bootstrap · 1 °C başına ozon",
              f"{ceza.iloc[0]['ozon_artisi_per_C']:+.2f} µg/m³",
              help=f"%95 aralık: {ceza.iloc[0]['ozon_artisi_per_C_alt95']:.2f} – "
                   f"{ceza.iloc[0]['ozon_artisi_per_C_ust95']:.2f}")
    b2.metric("Bayesyen regresyon · 1 °C başına ozon", f"{te['estimate']:+.2f} µg/m³",
              help=f"%95 inanılırlık aralığı: {te['posteriorCredible95'][0]:.2f} – "
                   f"{te['posteriorCredible95'][1]:.2f}")
    b3.metric("Bayes: katsayının pozitif olma olasılığı",
              f"%{te.get('probabilityPositive', float('nan')) * 100:.1f}")
    rmse = bayes.get("validation", {}).get("ozoneRmseUgM3")
    st.caption("Doğrusal olmayan bir yapay zekâ modeli ile yorumlanabilir bir Bayes modeli ayrı ayrı "
               "kuruldu. Katsayıların yakın çıkması, iklim cezası bulgusunun yönteme bağlı olmadığını gösterir."
               + (f" Bayes modeli yıl-dışarıda doğrulama hatası: RMSE = {rmse:.1f} µg/m³." if rmse else ""))

if ibb and ibb.get("annual"):
    st.subheader("🏭 Gerçek ölçümler: İBB hava kalitesi istasyonları")
    ib = pd.DataFrame(ibb["annual"]).sort_values("year")
    kols = [c for c in ["pm10", "no2", "o3"] if c in ib]
    ad_k = {"pm10": "PM10", "no2": "NO₂", "o3": "O₃"}
    ibf = go.Figure()
    for c in kols:
        ibf.add_scatter(x=ib["year"], y=ib[c], mode="lines+markers", name=ad_k[c])
    ibf.update_layout(height=300, margin=dict(t=10, b=10), xaxis_title="Yıl",
                      yaxis_title="Yıllık ortalama (µg/m³)", legend=dict(orientation="h", y=1.12))
    ciz(ibf)
    st.caption("Kaynak: İBB Açık Veri, istasyon ölçümleri (yıllık ortalama). Bu seri modelin bir "
               "sonraki adımda doğrulanacağı ölçüm verisidir; 2026 yılı kısmidir.")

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
    st.markdown("**İki dönemi karşılaştır: değişimin yüzde kaçı hava koşullarından?**")
    yillar = sorted(ayristirma["yil"].unique())
    k1_, k2_, k3_ = st.columns(3)
    yil_a = k1_.selectbox("Önceki yıl", yillar, index=max(0, len(yillar) - 3))
    yil_b = k2_.selectbox("Sonraki yıl", yillar, index=len(yillar) - 2)
    mevsim = k3_.selectbox("Dönem", ["Tüm yıl", "Yaz (Haz–Ağu)", "Kış (Ara–Şub)"])
    ay_ = pd.to_datetime(ayristirma["tarih"]).dt.month
    filtre = {"Tüm yıl": ay_ > 0, "Yaz (Haz–Ağu)": ay_.isin([6, 7, 8]),
              "Kış (Ara–Şub)": ay_.isin([12, 1, 2])}[mevsim]
    sec = ayristirma[(ayristirma["ilce"] == ilce) & filtre]
    A, B = sec[sec["yil"] == yil_a], sec[sec["yil"] == yil_b]
    if len(A) and len(B):
        d_top = B["ozon_8s_max"].mean() - A["ozon_8s_max"].mean()
        d_hava = B["hava_katkisi"].mean() - A["hava_katkisi"].mean()
        d_diger = d_top - d_hava
        t1, t2, t3 = st.columns(3)
        t1.metric("Toplam değişim (ozon)", f"{d_top:+.1f} µg/m³",
                  f"%{100 * d_top / A['ozon_8s_max'].mean():+.0f}", delta_color="off")
        t2.metric("Hava koşullarından", f"{d_hava:+.1f} µg/m³")
        t3.metric("Hava dışı etkenlerden", f"{d_diger:+.1f} µg/m³")
        if abs(d_top) >= 0.5:
            pay = 100 * d_hava / d_top
            st.info(f"**{ilce}, {mevsim.lower()}, {yil_a} → {yil_b}:** ozondaki değişimin "
                    f"yaklaşık **%{pay:.0f}**'i hava koşullarıyla açıklanıyor (SHAP ayrıştırması). "
                    "Pay %100'ü aşıyorsa hava etkisi ile hava dışı etkiler zıt yönde çalışmıştır.")
        else:
            st.info("Bu iki dönem arasında ozon neredeyse hiç değişmemiş; yüzde payı anlamlı değil.")
    st.caption("İki çizgi arasındaki fark = o yıl havanın etkisi. Arındırılmış çizgideki değişim hava "
               "dışı etkenlerdir (emisyon + CAMS veri ürünü değişimi; 2016 ve 2022 sıçramaları tüm "
               "ilçelerde eş zamanlı).")

# ---------------------------------------------------------------- KAYNAKLAR
st.subheader("Veri katmanı")
v1, v2, v3 = st.columns(3)
v1.markdown('<div class="kart"><b>ERA5 · CAMS</b><br>Open-Meteo, 2013–2026 saatlik, 5 ilçe. '
            'Meteoroloji reanalizi + hava kalitesi <i>model</i> verisi (CC BY 4.0).</div>',
            unsafe_allow_html=True)
v2.markdown('<div class="kart"><b>İBB · TÜİK</b><br>İBB istasyon ölçümleri (2021–2026, doğrulama) · '
            'TÜİK ADNKS 2025 nüfus, 0–14 ve 65+ yaş.</div>', unsafe_allow_html=True)
v3.markdown('<div class="kart"><b>Eşikler ve politika</b><br>DSÖ 2021 Hava Kalitesi Kılavuzu · '
            'İstanbul Temiz Hava Eylem Planı 2025–2029 · YİDEP Yönetmeliği (2026).</div>',
            unsafe_allow_html=True)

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
