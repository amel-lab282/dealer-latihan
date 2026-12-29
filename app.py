import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import json
import re

# =====================================================
# 1. KONFIGURASI
# =====================================================

st.set_page_config(
    page_title="Dealer Latihan",
    page_icon="🏍️",
    layout="wide"
)

FILE_EXCEL = "simulasi_penjualan_maharani_motor_2026.xlsx"
SHEET_NAME = "Transaksi_Selesai"

URL_GEOJSON = (
    "https://raw.githubusercontent.com/aaronsanger/idn-geojson/"
    "refs/heads/main/districts/35_24.geojson"
)

# =====================================================
# 2. FUNGSI BANTU
# =====================================================

def format_rupiah(angka):
    angka = float(angka or 0)

    if abs(angka) >= 1_000_000_000:
        return f"Rp{angka / 1_000_000_000:.2f} M"

    if abs(angka) >= 1_000_000:
        return f"Rp{angka / 1_000_000:.2f} jt"

    if abs(angka) >= 1_000:
        return f"Rp{angka / 1_000:.1f} rb"

    return f"Rp{angka:,.0f}"


def format_persen(nilai):
    return f"{nilai:.1f}%"


def normalisasi_kecamatan(nama):
    if pd.isna(nama):
        return None

    nama = str(nama).strip().upper()
    nama = nama.replace("KECAMATAN ", "")
    nama = nama.replace("KEC. ", "")
    nama = nama.replace("KEC.", "")
    nama = " ".join(nama.split())

    return f"KEC. {nama}" if nama else None


def format_bulan(nilai):
    return pd.to_datetime(nilai).strftime("%b %Y")


# =====================================================
# 3. MEMBACA DATA
# =====================================================

@st.cache_data
def load_data():
    data = pd.read_excel(
        FILE_EXCEL,
        sheet_name=SHEET_NAME
    )

    data["tanggal_transaksi"] = pd.to_datetime(
        data["tanggal_transaksi"],
        errors="coerce"
    )

    kolom_angka = [
        "total_penjualan_rp",
        "harga_daftar_rp",
        "diskon_rp",
        "uang_muka_rp",
        "sisa_pembiayaan_rp",
        "estimasi_hpp_simulasi_rp",
        "estimasi_laba_kotor_simulasi_rp"
    ]

    for kolom in kolom_angka:
        if kolom in data.columns:
            data[kolom] = pd.to_numeric(
                data[kolom],
                errors="coerce"
            ).fillna(0)

    kolom_wajib = [
        "tanggal_transaksi",
        "id_transaksi",
        "total_penjualan_rp"
    ]

    data = data.dropna(
        subset=kolom_wajib
    ).copy()

    data["wilayah_normal"] = data[
        "wilayah_kecamatan"
    ].apply(normalisasi_kecamatan)

    return data


@st.cache_data(ttl=3600)
def load_geojson():
    response = requests.get(
        URL_GEOJSON,
        timeout=30
    )

    response.raise_for_status()

    geojson = response.json()

    if geojson.get("type") != "FeatureCollection":
        raise ValueError("Format GeoJSON tidak sesuai.")

    return geojson


try:
    df = load_data()

except Exception as e:
    st.error(f"Gagal membaca dataset: {e}")
    st.info(
        "Pastikan file Excel berada satu folder dengan app.py "
        "dan nama file serta sheet sudah sesuai."
    )
    st.stop()


if df.empty:
    st.error("Dataset tidak memiliki data transaksi yang dapat dianalisis.")
    st.stop()


# =====================================================
# 4. JUDUL DASHBOARD
# =====================================================

st.title("🏍️ DEALER LATIHAN")

st.subheader(
    "Dashboard Analisis dan Visualisasi Penjualan Sepeda Motor"
)

st.caption(
    "Dashboard untuk mengeksplorasi performa penjualan, "
    "produk, pembayaran, wilayah, sales, dan perilaku pelanggan "
    "berdasarkan dataset simulasi tahun 2026."
)

st.divider()


# =====================================================
# 5. FILTER SIDEBAR
# =====================================================

st.sidebar.title("⚙️ Filter Dashboard")

st.sidebar.subheader("Periode")

tanggal_min = df["tanggal_transaksi"].min().date()
tanggal_max = df["tanggal_transaksi"].max().date()

mode_periode = st.sidebar.radio(
    "Pilih periode:",
    [
        "Semua Periode",
        "Pilih Bulan",
        "Rentang Tanggal"
    ]
)

if mode_periode == "Pilih Bulan":

    daftar_bulan = sorted(
        df["tanggal_transaksi"]
        .dt.to_period("M")
        .dropna()
        .unique()
    )

    pilihan_bulan = st.sidebar.selectbox(
        "Pilih bulan:",
        daftar_bulan,
        format_func=lambda x: x.strftime("%B %Y")
    )

    data = df[
        df["tanggal_transaksi"].dt.to_period("M")
        == pilihan_bulan
    ].copy()


elif mode_periode == "Rentang Tanggal":

    rentang = st.sidebar.date_input(
        "Pilih rentang tanggal:",
        value=(tanggal_min, tanggal_max),
        min_value=tanggal_min,
        max_value=tanggal_max
    )

    if not isinstance(rentang, (tuple, list)) or len(rentang) != 2:
        st.sidebar.info("Silakan pilih tanggal awal dan akhir.")
        st.stop()

    tanggal_awal, tanggal_akhir = rentang

    if tanggal_awal > tanggal_akhir:
        st.sidebar.error("Tanggal awal tidak boleh melebihi tanggal akhir.")
        st.stop()

    data = df[
        (df["tanggal_transaksi"].dt.date >= tanggal_awal) &
        (df["tanggal_transaksi"].dt.date <= tanggal_akhir)
    ].copy()


else:
    data = df.copy()


st.sidebar.divider()
st.sidebar.subheader("Filter Penjualan")


filter_config = [
    ("tipe_motor", "Tipe Motor"),
    ("metode_pembayaran", "Metode Pembayaran"),
    ("wilayah_kecamatan", "Kecamatan"),
    ("kode_sales", "Kode Sales")
]


for kolom, label in filter_config:

    pilihan = sorted(
        data[kolom].dropna().unique().tolist()
    )

    opsi = st.sidebar.multiselect(
        label,
        pilihan,
        default=pilihan
    )

    data = data[
        data[kolom].isin(opsi)
    ]


if data.empty:
    st.warning("Tidak ada transaksi yang sesuai dengan filter.")
    st.stop()


# =====================================================
# 6. RINGKASAN PENJUALAN
# =====================================================

st.header("1. Ringkasan Penjualan")

total_omzet = data["total_penjualan_rp"].sum()

total_transaksi = data["id_transaksi"].nunique()

rata_transaksi = (
    total_omzet / total_transaksi
    if total_transaksi > 0 else 0
)

total_laba = data[
    "estimasi_laba_kotor_simulasi_rp"
].sum()

total_diskon = data["diskon_rp"].sum()

total_dp = data["uang_muka_rp"].sum()

total_pelanggan = data[
    "id_pelanggan_simulasi"
].nunique()

margin = (
    total_laba / total_omzet * 100
    if total_omzet > 0 else 0
)


kpi = st.columns(4)

kpi[0].metric(
    "Total Omzet",
    format_rupiah(total_omzet)
)

kpi[1].metric(
    "Jumlah Transaksi",
    f"{total_transaksi:,}"
)

kpi[2].metric(
    "Rata-rata Nilai Transaksi",
    format_rupiah(rata_transaksi)
)

kpi[3].metric(
    "Estimasi Laba Kotor",
    format_rupiah(total_laba)
)


kpi2 = st.columns(4)

kpi2[0].metric(
    "Margin Laba Kotor",
    format_persen(margin)
)

kpi2[1].metric(
    "Total Diskon",
    format_rupiah(total_diskon)
)

kpi2[2].metric(
    "Total Uang Muka",
    format_rupiah(total_dp)
)

kpi2[3].metric(
    "Pelanggan Unik",
    f"{total_pelanggan:,}"
)


st.caption(
    "Catatan: laba kotor merupakan estimasi berdasarkan dataset simulasi. "
    "Jumlah transaksi tidak dianggap sama dengan jumlah unit sepeda motor."
)

st.divider()


# =====================================================
# 7. TREN PENJUALAN
# =====================================================

st.header("2. Tren Penjualan")

tren = (
    data.groupby(
        data["tanggal_transaksi"].dt.to_period("M")
    )
    .agg(
        omzet=("total_penjualan_rp", "sum"),
        transaksi=("id_transaksi", "nunique"),
        laba=("estimasi_laba_kotor_simulasi_rp", "sum")
    )
    .reset_index()
)

tren["bulan"] = tren[
    "tanggal_transaksi"
].dt.to_timestamp()

kolom1, kolom2 = st.columns(2)

with kolom1:

    fig = px.line(
        tren,
        x="bulan",
        y="omzet",
        markers=True,
        title="Tren Omzet Penjualan Bulanan",
        labels={
            "bulan": "Bulan",
            "omzet": "Omzet (Rp)"
        }
    )

    fig.update_layout(
        hovermode="x unified"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with kolom2:

    fig = px.bar(
        tren,
        x="bulan",
        y="transaksi",
        text_auto=True,
        title="Jumlah Transaksi per Bulan",
        labels={
            "bulan": "Bulan",
            "transaksi": "Jumlah Transaksi"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


fig = px.line(
    tren,
    x="bulan",
    y="laba",
    markers=True,
    title="Tren Estimasi Laba Kotor Bulanan",
    labels={
        "bulan": "Bulan",
        "laba": "Estimasi Laba Kotor (Rp)"
    }
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()


# =====================================================
# 8. ANALISIS PRODUK
# =====================================================

st.header("3. Analisis Produk")

produk = (
    data.groupby("tipe_motor")
    .agg(
        omzet=("total_penjualan_rp", "sum"),
        transaksi=("id_transaksi", "nunique"),
        laba=("estimasi_laba_kotor_simulasi_rp", "sum"),
        diskon=("diskon_rp", "sum")
    )
    .reset_index()
    .sort_values("omzet", ascending=False)
)

col1, col2 = st.columns(2)

with col1:

    fig = px.bar(
        produk.sort_values("transaksi"),
        x="transaksi",
        y="tipe_motor",
        orientation="h",
        text_auto=True,
        title="Jumlah Transaksi Berdasarkan Tipe Motor",
        labels={
            "transaksi": "Jumlah Transaksi",
            "tipe_motor": "Tipe Motor"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with col2:

    fig = px.bar(
        produk.sort_values("omzet"),
        x="omzet",
        y="tipe_motor",
        orientation="h",
        text_auto=".2s",
        title="Omzet Berdasarkan Tipe Motor",
        labels={
            "omzet": "Omzet (Rp)",
            "tipe_motor": "Tipe Motor"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.subheader("Analisis Varian Motor")

varian = (
    data.groupby(["tipe_motor", "varian"])
    .agg(
        transaksi=("id_transaksi", "nunique"),
        omzet=("total_penjualan_rp", "sum")
    )
    .reset_index()
    .sort_values("transaksi", ascending=False)
)

fig = px.bar(
    varian,
    x="varian",
    y="transaksi",
    color="tipe_motor",
    barmode="group",
    title="Jumlah Transaksi Berdasarkan Varian",
    labels={
        "varian": "Varian",
        "transaksi": "Jumlah Transaksi",
        "tipe_motor": "Tipe Motor"
    }
)

st.plotly_chart(
    fig,
    use_container_width=True
)


st.subheader("Analisis Diskon")

diskon_produk = (
    data.groupby("tipe_motor")
    .agg(
        total_diskon=("diskon_rp", "sum"),
        rata_diskon=("diskon_rp", "mean")
    )
    .reset_index()
    .sort_values("total_diskon", ascending=False)
)

fig = px.bar(
    diskon_produk,
    x="tipe_motor",
    y="total_diskon",
    text_auto=".2s",
    title="Total Diskon Berdasarkan Tipe Motor",
    labels={
        "tipe_motor": "Tipe Motor",
        "total_diskon": "Total Diskon (Rp)"
    }
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()


# =====================================================
# 9. ANALISIS PARETO
# =====================================================

st.header("4. Analisis Pareto Produk")

pareto = (
    data.groupby("tipe_motor")["total_penjualan_rp"]
    .sum()
    .reset_index()
    .sort_values("total_penjualan_rp", ascending=False)
)

total_pareto = pareto[
    "total_penjualan_rp"
].sum()

if total_pareto > 0:

    pareto["kontribusi"] = (
        pareto["total_penjualan_rp"] /
        total_pareto * 100
    )

    pareto["kumulatif"] = (
        pareto["kontribusi"].cumsum()
    )

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=pareto["tipe_motor"],
            y=pareto["total_penjualan_rp"],
            name="Omzet",
            yaxis="y1"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=pareto["tipe_motor"],
            y=pareto["kumulatif"],
            name="Persentase Kumulatif",
            mode="lines+markers",
            yaxis="y2"
        )
    )

    fig.add_hline(
        y=80,
        line_dash="dash",
        line_color="red",
        yref="y2",
        annotation_text="Batas 80%"
    )

    fig.update_layout(
        title="Diagram Pareto Kontribusi Omzet Produk",
        xaxis_title="Tipe Motor",
        yaxis=dict(
            title="Omzet (Rp)"
        ),
        yaxis2=dict(
            title="Persentase Kumulatif (%)",
            overlaying="y",
            side="right",
            range=[0, 110]
        ),
        legend=dict(
            orientation="h",
            y=1.12
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Tabel Kontribusi Pareto")

    tabel_pareto = pareto.copy()

    tabel_pareto["Omzet"] = tabel_pareto[
        "total_penjualan_rp"
    ].apply(format_rupiah)

    tabel_pareto["Kontribusi"] = (
        tabel_pareto["kontribusi"].map(
            lambda x: f"{x:.2f}%"
        )
    )

    tabel_pareto["Kumulatif"] = (
        tabel_pareto["kumulatif"].map(
            lambda x: f"{x:.2f}%"
        )
    )

    st.dataframe(
        tabel_pareto[
            ["tipe_motor", "Omzet", "Kontribusi", "Kumulatif"]
        ].rename(
            columns={"tipe_motor": "Tipe Motor"}
        ),
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("Belum tersedia omzet untuk analisis Pareto.")

st.divider()


# =====================================================
# 10. ANALISIS PEMBAYARAN
# =====================================================

st.header("5. Analisis Metode Pembayaran")

pembayaran = (
    data.groupby("metode_pembayaran")
    .agg(
        transaksi=("id_transaksi", "nunique"),
        omzet=("total_penjualan_rp", "sum"),
        uang_muka=("uang_muka_rp", "sum"),
        pembiayaan=("sisa_pembiayaan_rp", "sum")
    )
    .reset_index()
)

col1, col2 = st.columns(2)

with col1:

    fig = px.pie(
        pembayaran,
        names="metode_pembayaran",
        values="transaksi",
        hole=0.45,
        title="Proporsi Transaksi Berdasarkan Pembayaran"
    )

    fig.update_traces(
        textinfo="percent+label"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with col2:

    fig = px.bar(
        pembayaran,
        x="metode_pembayaran",
        y="omzet",
        text_auto=".2s",
        title="Omzet Berdasarkan Metode Pembayaran",
        labels={
            "metode_pembayaran": "Metode Pembayaran",
            "omzet": "Omzet (Rp)"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.subheader("Rincian Pembayaran")

fig = go.Figure()

fig.add_trace(
    go.Bar(
        x=pembayaran["metode_pembayaran"],
        y=pembayaran["uang_muka"],
        name="Uang Muka"
    )
)

fig.add_trace(
    go.Bar(
        x=pembayaran["metode_pembayaran"],
        y=pembayaran["pembiayaan"],
        name="Sisa Pembiayaan"
    )
)

fig.update_layout(
    barmode="group",
    title="Uang Muka dan Sisa Pembiayaan",
    xaxis_title="Metode Pembayaran",
    yaxis_title="Nominal (Rp)"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.divider()


# =====================================================
# 11. ANALISIS WILAYAH DAN SALES
# =====================================================

st.header("6. Analisis Wilayah dan Sales")

wilayah = (
    data.groupby("wilayah_normal")
    .agg(
        transaksi=("id_transaksi", "nunique"),
        omzet=("total_penjualan_rp", "sum"),
        pelanggan=("id_pelanggan_simulasi", "nunique")
    )
    .reset_index()
    .sort_values("omzet", ascending=False)
)

col1, col2 = st.columns(2)

with col1:

    fig = px.bar(
        wilayah.sort_values("omzet"),
        x="omzet",
        y="wilayah_normal",
        orientation="h",
        text_auto=".2s",
        title="Omzet Berdasarkan Kecamatan",
        labels={
            "omzet": "Omzet (Rp)",
            "wilayah_normal": "Kecamatan"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with col2:

    fig = px.bar(
        wilayah.sort_values("transaksi"),
        x="transaksi",
        y="wilayah_normal",
        orientation="h",
        text_auto=True,
        title="Jumlah Transaksi Berdasarkan Kecamatan",
        labels={
            "transaksi": "Jumlah Transaksi",
            "wilayah_normal": "Kecamatan"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.subheader("Peta Persebaran Penjualan Kecamatan")

indikator_peta = st.selectbox(
    "Pilih indikator peta:",
    [
        "Omzet",
        "Jumlah Transaksi",
        "Jumlah Pelanggan"
    ]
)

if indikator_peta == "Omzet":
    kolom_peta = "omzet"
elif indikator_peta == "Jumlah Transaksi":
    kolom_peta = "transaksi"
else:
    kolom_peta = "pelanggan"


try:

    geojson = load_geojson()

    # Mencari properti nama wilayah di GeoJSON
    properti_nama = None

    if geojson.get("features"):

        daftar_properti = geojson["features"][0]["properties"].keys()

        kandidat = [
            "name",
            "NAME_3",
            "NAMOBJ",
            "name_3",
            "district"
        ]

        for kandidat_nama in kandidat:
            if kandidat_nama in daftar_properti:
                properti_nama = kandidat_nama
                break

    if properti_nama is None:
        st.warning(
            "Kolom nama kecamatan pada GeoJSON belum dapat dikenali. "
            "Grafik peringkat kecamatan tetap tersedia."
        )

    else:

        peta_data = wilayah.copy()

        peta_data["wilayah_peta"] = (
            peta_data["wilayah_normal"]
            .apply(normalisasi_kecamatan)
        )

        # Menyesuaikan nama kecamatan di GeoJSON
        for feature in geojson["features"]:

            nama_geo = feature["properties"].get(
                properti_nama
            )

            feature["properties"]["nama_normal"] = (
                normalisasi_kecamatan(nama_geo)
            )

        fig = px.choropleth_mapbox(
            peta_data,
            geojson=geojson,
            locations="wilayah_peta",
            featureidkey="properties.nama_normal",
            color=kolom_peta,
            hover_name="wilayah_peta",
            hover_data={
                "omzet": ":,.0f",
                "transaksi": True,
                "pelanggan": True,
                "wilayah_peta": False
            },
            mapbox_style="carto-positron",
            zoom=8,
            center={
                "lat": -6.88,
                "lon": 112.35
            },
            opacity=0.7,
            color_continuous_scale="Blues",
            title=f"Peta Persebaran {indikator_peta}"
        )

        fig.update_layout(
            margin={
                "r": 0,
                "t": 50,
                "l": 0,
                "b": 0
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

except Exception as e:

    st.warning(
        f"Peta belum dapat ditampilkan: {e}"
    )

    st.caption(
        "Pastikan koneksi internet dan sumber GeoJSON tersedia."
    )


st.subheader("Performa Sales")

sales = (
    data.groupby("kode_sales")
    .agg(
        transaksi=("id_transaksi", "nunique"),
        omzet=("total_penjualan_rp", "sum"),
        laba=("estimasi_laba_kotor_simulasi_rp", "sum")
    )
    .reset_index()
    .sort_values("omzet", ascending=False)
)

col1, col2 = st.columns(2)

with col1:

    fig = px.bar(
        sales.sort_values("omzet"),
        x="omzet",
        y="kode_sales",
        orientation="h",
        text_auto=".2s",
        title="Omzet Berdasarkan Kode Sales",
        labels={
            "omzet": "Omzet (Rp)",
            "kode_sales": "Kode Sales"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with col2:

    fig = px.bar(
        sales.sort_values("transaksi"),
        x="transaksi",
        y="kode_sales",
        orientation="h",
        text_auto=True,
        title="Jumlah Transaksi Berdasarkan Sales",
        labels={
            "transaksi": "Jumlah Transaksi",
            "kode_sales": "Kode Sales"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.divider()


# =====================================================
# 12. PERILAKU TRANSAKSI DAN PELANGGAN
# =====================================================

st.header("7. Perilaku Transaksi dan Pelanggan")

col1, col2 = st.columns(2)

with col1:

    harian = (
        data.groupby(
            data["tanggal_transaksi"].dt.date
        )["id_transaksi"]
        .nunique()
        .reset_index(name="transaksi")
        .rename(
            columns={"tanggal_transaksi": "tanggal"}
        )
    )

    fig = px.line(
        harian,
        x="tanggal",
        y="transaksi",
        markers=True,
        title="Frekuensi Transaksi Harian",
        labels={
            "tanggal": "Tanggal",
            "transaksi": "Jumlah Transaksi"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with col2:

    fig = px.histogram(
        data,
        x="total_penjualan_rp",
        nbins=20,
        title="Distribusi Nilai Transaksi",
        labels={
            "total_penjualan_rp": "Nilai Transaksi (Rp)",
            "count": "Frekuensi"
        }
    )

    fig.update_layout(
        yaxis_title="Frekuensi Transaksi"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.subheader("Analisis Pelanggan Baru dan Berulang")

if "id_pelanggan_simulasi" in df.columns:

    # Tanggal transaksi pertama dihitung dari seluruh dataset,
    # bukan hanya data yang sedang difilter.
    riwayat_pelanggan = (
        df.dropna(
            subset=["id_pelanggan_simulasi"]
        )
        .groupby("id_pelanggan_simulasi")[
            "tanggal_transaksi"
        ]
        .min()
        .rename("transaksi_pertama")
    )

    pelanggan_terpilih = data.dropna(
        subset=["id_pelanggan_simulasi"]
    ).copy()

    pelanggan_terpilih = pelanggan_terpilih.join(
        riwayat_pelanggan,
        on="id_pelanggan_simulasi"
    )

    pelanggan_terpilih["status_pelanggan"] = (
        pelanggan_terpilih["transaksi_pertama"]
        .apply(
            lambda x: (
                "Pelanggan baru"
                if x >= data["tanggal_transaksi"].min()
                else "Pelanggan berulang"
            )
        )
    )

    status_pelanggan = (
        pelanggan_terpilih.groupby("status_pelanggan")[
            "id_pelanggan_simulasi"
        ]
        .nunique()
        .reset_index(name="pelanggan")
    )

    fig = px.pie(
        status_pelanggan,
        names="status_pelanggan",
        values="pelanggan",
        hole=0.45,
        title="Proporsi Pelanggan Baru dan Berulang"
    )

    fig.update_traces(
        textinfo="percent+label"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Pelanggan baru adalah pelanggan yang tanggal transaksi "
        "pertamanya dalam seluruh dataset berada pada periode terpilih. "
        "Pelanggan berulang adalah pelanggan yang sudah pernah bertransaksi "
        "sebelum periode terpilih."
    )

else:

    st.info(
        "Kolom ID pelanggan tidak tersedia."
    )


st.divider()


# =====================================================
# 13. FOOTER
# =====================================================

st.caption(
    "DEALER LATIHAN | Dashboard Analisis dan Visualisasi "
    "Data Penjualan Sepeda Motor | Dataset Simulasi 2026"
)
