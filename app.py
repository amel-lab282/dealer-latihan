
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests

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

WARNA = ["#2563EB", "#60A5FA", "#93C5FD", "#DBEAFE"]


# =====================================================
# 2. FUNGSI BANTU
# =====================================================
def rupiah(nilai):
    nilai = float(nilai or 0)
    if abs(nilai) >= 1_000_000_000:
        return f"Rp{nilai / 1_000_000_000:.2f} M"
    if abs(nilai) >= 1_000_000:
        return f"Rp{nilai / 1_000_000:.2f} jt"
    return f"Rp{nilai:,.0f}"


def normalisasi_kecamatan(nama):
    if pd.isna(nama):
        return None

    nama = str(nama).strip().upper()
    nama = nama.replace("KECAMATAN ", "")
    nama = nama.replace("KEC. ", "")
    nama = nama.replace("KEC.", "")
    nama = " ".join(nama.split())

    return f"KEC. {nama}" if nama else None


# =====================================================
# 3. MEMUAT DATA
# =====================================================
@st.cache_data
def load_data():
    df = pd.read_excel(
        FILE_EXCEL,
        sheet_name=SHEET_NAME
    )

    kolom_tanggal = "tanggal_transaksi"
    df[kolom_tanggal] = pd.to_datetime(
        df[kolom_tanggal],
        errors="coerce"
    )

    kolom_angka = [
        "harga_daftar_rp",
        "diskon_rp",
        "total_penjualan_rp",
        "uang_muka_rp",
        "sisa_pembiayaan_rp",
        "estimasi_hpp_simulasi_rp",
        "estimasi_laba_kotor_simulasi_rp"
    ]

    for kolom in kolom_angka:
        df[kolom] = pd.to_numeric(
            df[kolom],
            errors="coerce"
        ).fillna(0)

    df = df.dropna(
        subset=[
            "tanggal_transaksi",
            "id_transaksi",
            "total_penjualan_rp"
        ]
    )

    return df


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
    st.error(f"Gagal membaca data Excel: {e}")
    st.info(
        "Pastikan file Excel berada dalam satu folder "
        "dengan app.py dan nama file sudah sesuai."
    )
    st.stop()


# =====================================================
# 4. JUDUL DASHBOARD
# =====================================================
st.title("🏍️ Dealer Latihan")
st.subheader("Dashboard Analisis dan Visualisasi Penjualan Sepeda Motor")
st.caption(
    "Dashboard untuk mengeksplorasi kinerja penjualan, "
    "produk, metode pembayaran, dan persebaran wilayah."
)

st.divider()


# =====================================================
# 5. FILTER DASHBOARD
# =====================================================
st.sidebar.title("Filter Dashboard")

tanggal_min = df["tanggal_transaksi"].min().date()
tanggal_max = df["tanggal_transaksi"].max().date()

rentang = st.sidebar.date_input(
    "Periode transaksi",
    value=(tanggal_min, tanggal_max),
    min_value=tanggal_min,
    max_value=tanggal_max
)

if not isinstance(rentang, (tuple, list)) or len(rentang) != 2:
    st.info("Silakan pilih tanggal awal dan tanggal akhir.")
    st.stop()

tanggal_awal, tanggal_akhir = rentang

if tanggal_awal > tanggal_akhir:
    st.error("Tanggal awal tidak boleh melebihi tanggal akhir.")
    st.stop()

data = df[
    (df["tanggal_transaksi"].dt.date >= tanggal_awal) &
    (df["tanggal_transaksi"].dt.date <= tanggal_akhir)
].copy()

filter_kolom = [
    ("tipe_motor", "Tipe Motor"),
    ("metode_pembayaran", "Metode Pembayaran"),
    ("wilayah_kecamatan", "Kecamatan")
]

for kolom, label in filter_kolom:
    pilihan = sorted(data[kolom].dropna().unique().tolist())

    pilihan_filter = st.sidebar.multiselect(
        label,
        pilihan,
        default=pilihan
    )

    data = data[data[kolom].isin(pilihan_filter)]

if data.empty:
    st.warning("Tidak ada data pada filter yang dipilih.")
    st.stop()


# =====================================================
# 6. RINGKASAN PENJUALAN
# =====================================================
st.header("Ringkasan Penjualan")

omzet = data["total_penjualan_rp"].sum()
transaksi = data["id_transaksi"].nunique()
rata_transaksi = omzet / transaksi if transaksi else 0

laba = data["estimasi_laba_kotor_simulasi_rp"].sum()
margin = laba / omzet * 100 if omzet else 0

pelanggan = data["id_pelanggan_simulasi"].nunique()

k1, k2, k3, k4, k5 = st.columns(5)

k1.metric("Total Omzet", rupiah(omzet))
k2.metric("Jumlah Transaksi", f"{transaksi:,}")
k3.metric("Rata-rata Transaksi", rupiah(rata_transaksi))
k4.metric("Estimasi Laba Kotor", rupiah(laba))
k5.metric("Pelanggan Unik", f"{pelanggan:,}")

st.caption(
    f"Estimasi margin laba kotor: {margin:.1f}%. "
    "Nilai laba dan margin merupakan estimasi berdasarkan dataset simulasi."
)

st.divider()


# =====================================================
# 7. TREN PENJUALAN
# =====================================================
st.header("1. Tren Penjualan")

tren = (
    data.assign(
        bulan=data["tanggal_transaksi"].dt.to_period("M").dt.to_timestamp()
    )
    .groupby("bulan")
    .agg(
        omzet=("total_penjualan_rp", "sum"),
        transaksi=("id_transaksi", "nunique")
    )
    .reset_index()
)

kiri, kanan = st.columns(2)

with kiri:
    fig = px.line(
        tren,
        x="bulan",
        y="omzet",
        markers=True,
        title="Tren Omzet Bulanan",
        labels={
            "bulan": "Bulan",
            "omzet": "Omzet (Rp)"
        }
    )

    fig.update_traces(
        line=dict(color="#2563EB", width=3),
        hovertemplate="Bulan: %{x|%B %Y}<br>"
                      "Omzet: Rp%{y:,.0f}<extra></extra>"
    )

    fig.update_layout(
        hovermode="x unified",
        yaxis_tickprefix="Rp",
        yaxis_tickformat="~s"
    )

    st.plotly_chart(fig, use_container_width=True)

with kanan:
    fig = px.bar(
        tren,
        x="bulan",
        y="transaksi",
        text="transaksi",
        title="Jumlah Transaksi Bulanan",
        labels={
            "bulan": "Bulan",
            "transaksi": "Jumlah Transaksi"
        }
    )

    fig.update_traces(
        marker_color="#60A5FA",
        textposition="outside"
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()


# =====================================================
# 8. ANALISIS PRODUK DAN PARETO
# =====================================================
st.header("2. Analisis Produk")

produk = (
    data.groupby("tipe_motor")
    .agg(
        transaksi=("id_transaksi", "nunique"),
        omzet=("total_penjualan_rp", "sum")
    )
    .reset_index()
    .sort_values("omzet", ascending=False)
)

kiri, kanan = st.columns(2)

with kiri:
    fig = px.bar(
        produk.sort_values("transaksi"),
        x="transaksi",
        y="tipe_motor",
        orientation="h",
        text="transaksi",
        title="Jumlah Transaksi berdasarkan Tipe Motor",
        labels={
            "transaksi": "Jumlah Transaksi",
            "tipe_motor": "Tipe Motor"
        }
    )

    fig.update_traces(
        marker_color="#2563EB",
        textposition="outside"
    )

    st.plotly_chart(fig, use_container_width=True)

with kanan:
    fig = px.bar(
        produk.sort_values("omzet"),
        x="omzet",
        y="tipe_motor",
        orientation="h",
        title="Omzet berdasarkan Tipe Motor",
        labels={
            "omzet": "Omzet (Rp)",
            "tipe_motor": "Tipe Motor"
        }
    )

    fig.update_traces(marker_color="#60A5FA")

    fig.update_layout(
        xaxis_tickprefix="Rp",
        xaxis_tickformat="~s"
    )

    st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 9. ANALISIS PARETO
# =====================================================
st.subheader("Analisis Pareto Penjualan")

pareto = produk.sort_values(
    "omzet",
    ascending=False
).copy()

total_omzet_pareto = pareto["omzet"].sum()

if total_omzet_pareto > 0:
    pareto["kontribusi"] = (
        pareto["omzet"] / total_omzet_pareto * 100
    )

    pareto["kumulatif"] = pareto["kontribusi"].cumsum()

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=pareto["tipe_motor"],
            y=pareto["omzet"],
            name="Omzet",
            marker_color="#60A5FA",
            hovertemplate="%{x}<br>"
                          "Omzet: Rp%{y:,.0f}<extra></extra>"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=pareto["tipe_motor"],
            y=pareto["kumulatif"],
            name="Kontribusi Kumulatif",
            mode="lines+markers",
            line=dict(color="#DC2626", width=3),
            yaxis="y2",
            hovertemplate="%{x}<br>"
                          "Kumulatif: %{y:.1f}%<extra></extra>"
        )
    )

    fig.add_hline(
        y=80,
        line_dash="dash",
        line_color="gray",
        yref="y2",
        annotation_text="Batas 80%"
    )

    fig.update_layout(
        title="Diagram Pareto berdasarkan Omzet",
        xaxis_title="Tipe Motor",
        yaxis=dict(
            title="Omzet (Rp)",
            tickprefix="Rp",
            tickformat="~s"
        ),
        yaxis2=dict(
            title="Persentase Kumulatif",
            overlaying="y",
            side="right",
            range=[0, 110],
            ticksuffix="%"
        ),
        legend=dict(orientation="h", y=1.12)
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        pareto[
            ["tipe_motor", "omzet", "kontribusi", "kumulatif"]
        ].rename(columns={
            "tipe_motor": "Tipe Motor",
            "omzet": "Omzet (Rp)",
            "kontribusi": "Kontribusi (%)",
            "kumulatif": "Kumulatif (%)"
        }).style.format({
            "Omzet (Rp)": "Rp{:,.0f}",
            "Kontribusi (%)": "{:.2f}%",
            "Kumulatif (%)": "{:.2f}%"
        }),
        use_container_width=True,
        hide_index=True
    )

st.divider()


# =====================================================
# 10. ANALISIS PEMBAYARAN
# =====================================================
st.header("3. Analisis Metode Pembayaran")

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

kiri, kanan = st.columns(2)

with kiri:
    fig = px.pie(
        pembayaran,
        names="metode_pembayaran",
        values="transaksi",
        hole=0.5,
        title="Komposisi Transaksi berdasarkan Pembayaran",
        color_discrete_sequence=WARNA
    )

    fig.update_traces(
        textinfo="percent+label",
        hovertemplate="%{label}<br>"
                      "Transaksi: %{value}<br>"
                      "Persentase: %{percent}<extra></extra>"
    )

    st.plotly_chart(fig, use_container_width=True)

with kanan:
    fig = px.bar(
        pembayaran,
        x="metode_pembayaran",
        y="omzet",
        text="omzet",
        title="Omzet berdasarkan Metode Pembayaran",
        labels={
            "metode_pembayaran": "Metode Pembayaran",
            "omzet": "Omzet (Rp)"
        }
    )

    fig.update_traces(
        marker_color="#2563EB",
        texttemplate="%{y:,.0f}",
        textposition="outside"
    )

    fig.update_layout(
        yaxis_tickprefix="Rp",
        yaxis_tickformat="~s"
    )

    st.plotly_chart(fig, use_container_width=True)

p1, p2 = st.columns(2)

p1.metric(
    "Total Uang Muka",
    rupiah(data["uang_muka_rp"].sum())
)

p2.metric(
    "Total Sisa Pembiayaan",
    rupiah(data["sisa_pembiayaan_rp"].sum())
)

st.divider()


# =====================================================
# 11. ANALISIS WILAYAH DAN PETA
# =====================================================
st.header("4. Persebaran Penjualan berdasarkan Wilayah")
st.caption(
    "Peta menampilkan wilayah kecamatan di Kabupaten Lamongan. "
    "Warna menunjukkan nilai penjualan berdasarkan data yang tersedia."
)

data_wilayah = data.copy()

data_wilayah["nama_peta"] = (
    data_wilayah["wilayah_kecamatan"]
    .apply(normalisasi_kecamatan)
)

indikator = st.selectbox(
    "Pilih indikator pada peta:",
    [
        "Omzet",
        "Jumlah Transaksi",
        "Jumlah Pelanggan"
    ]
)

if indikator == "Omzet":
    ringkasan_wilayah = (
        data_wilayah.groupby("nama_peta")["total_penjualan_rp"]
        .sum()
        .reset_index(name="nilai")
    )

elif indikator == "Jumlah Transaksi":
    ringkasan_wilayah = (
        data_wilayah.groupby("nama_peta")["id_transaksi"]
        .nunique()
        .reset_index(name="nilai")
    )

else:
    ringkasan_wilayah = (
        data_wilayah.groupby("nama_peta")["id_pelanggan_simulasi"]
        .nunique()
        .reset_index(name="nilai")
    )


# Memuat batas wilayah kecamatan
try:
    geojson = load_geojson()

    # Nama kecamatan di GeoJSON menggunakan properties.name
    nama_geojson = [
        feature["properties"]["name"]
        for feature in geojson["features"]
        if "name" in feature.get("properties", {})
    ]

    # Semua kecamatan pada peta tetap ditampilkan.
    peta = pd.DataFrame({
        "nama_peta": nama_geojson
    })

    peta = peta.merge(
        ringkasan_wilayah,
        on="nama_peta",
        how="left"
    )

    peta["nilai"] = peta["nilai"].fillna(0)

    fig = px.choropleth_map(
        peta,
        geojson=geojson,
        locations="nama_peta",
        featureidkey="properties.name",
        color="nilai",
        color_continuous_scale="Blues",
        map_style="carto-positron",
        center={
            "lat": -7.12,
            "lon": 112.35
        },
        zoom=8,
        opacity=0.7,
        hover_name="nama_peta",
        hover_data={
            "nilai": ":,.0f"
        },
        labels={
            "nilai": indikator
        }
    )

    fig.update_layout(
        height=620,
        margin={
            "r": 0,
            "t": 10,
            "l": 0,
            "b": 0
        },
        coloraxis_colorbar_title=indikator
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Kecamatan tanpa transaksi pada hasil filter ditampilkan "
        "dengan nilai nol. Arahkan kursor ke wilayah pada peta "
        "untuk melihat nilainya."
    )

    # Memeriksa kecamatan yang tidak cocok
    kecamatan_tidak_cocok = sorted(
        set(data_wilayah["nama_peta"].dropna())
        - set(nama_geojson)
    )

    if kecamatan_tidak_cocok:
        st.warning(
            "Nama kecamatan belum cocok dengan peta: "
            + ", ".join(kecamatan_tidak_cocok)
        )

except Exception as e:
    st.error(f"Peta gagal dimuat: {e}")
    st.info(
        "Pastikan aplikasi memiliki koneksi internet "
        "untuk mengambil data batas wilayah."
    )


# =====================================================
# 12. TABEL PERINGKAT KECAMATAN
# =====================================================
st.subheader("Peringkat Penjualan per Kecamatan")

peringkat = (
    data_wilayah.groupby("wilayah_kecamatan")
    .agg(
        transaksi=("id_transaksi", "nunique"),
        pelanggan=("id_pelanggan_simulasi", "nunique"),
        omzet=("total_penjualan_rp", "sum")
    )
    .reset_index()
    .sort_values("omzet", ascending=False)
)

peringkat = peringkat.rename(columns={
    "wilayah_kecamatan": "Kecamatan",
    "transaksi": "Jumlah Transaksi",
    "pelanggan": "Jumlah Pelanggan",
    "omzet": "Omzet (Rp)"
})

st.dataframe(
    peringkat.style.format({
        "Omzet (Rp)": "Rp{:,.0f}"
    }),
    use_container_width=True,
    hide_index=True
)

st.divider()

st.caption(
    "Sumber data: Dataset simulasi penjualan sepeda motor 2026. "
    "Nilai laba kotor merupakan estimasi dari dataset."
)
