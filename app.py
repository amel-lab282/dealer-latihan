
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# =====================================================
# 1. KONFIGURASI
# =====================================================

st.set_page_config(
    page_title="Dealer Latihan",
    page_icon="🏍️",
    layout="wide"
)

# =====================================================
# 2. FUNGSI FORMAT ANGKA
# =====================================================

def format_rupiah(angka):
    angka = float(angka)

    if abs(angka) >= 1_000_000_000:
        return f"Rp{angka / 1_000_000_000:.2f} M"

    elif abs(angka) >= 1_000_000:
        return f"Rp{angka / 1_000_000:.2f} jt"

    elif abs(angka) >= 1_000:
        return f"Rp{angka / 1_000:.1f} rb"

    return f"Rp{angka:,.0f}"


def format_persen(nilai):
    return f"{nilai:.1f}%"


# =====================================================
# 3. MEMBACA DATA EXCEL
# =====================================================

@st.cache_data
def load_data():

    file = "simulasi_penjualan_maharani_motor_2026.xlsx"

    data = pd.read_excel(
        file,
        sheet_name="Transaksi_Selesai"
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
            )

    data = data.dropna(
        subset=[
            "tanggal_transaksi",
            "id_transaksi",
            "total_penjualan_rp"
        ]
    )

    return data


try:
    df = load_data()

except Exception as e:
    st.error(f"Gagal membaca data: {e}")
    st.stop()


# =====================================================
# 4. JUDUL DASHBOARD
# =====================================================

st.title("🏍️ Dashboard Penjualan Dealer")

st.write(
    "Dashboard Analisis dan Visualisasi "
    "Data Penjualan Sepeda Motor"
)

st.caption(
    "Eksplorasi performa penjualan berdasarkan "
    "waktu, produk, pembayaran, wilayah, dan sales."
)

st.divider()


# =====================================================
# 5. SIDEBAR FILTER
# =====================================================

st.sidebar.title("⚙️ Filter Dashboard")

st.sidebar.subheader("Filter Periode")

mode_periode = st.sidebar.radio(
    "Pilih jenis periode:",
    [
        "Semua Periode",
        "Pilih Bulan",
        "Rentang Tanggal"
    ]
)

tanggal_min = df["tanggal_transaksi"].min().date()
tanggal_max = df["tanggal_transaksi"].max().date()

if mode_periode == "Pilih Bulan":

    daftar_bulan = sorted(
        df["tanggal_transaksi"]
        .dt.to_period("M")
        .unique()
    )

    pilihan_bulan = st.sidebar.selectbox(
        "Pilih bulan:",
        daftar_bulan,
        format_func=lambda x: x.strftime("%B %Y")
    )

    data_filter = df[
        df["tanggal_transaksi"].dt.to_period("M")
        == pilihan_bulan
    ].copy()

elif mode_periode == "Rentang Tanggal":

    rentang = st.sidebar.date_input(
        "Pilih tanggal:",
        value=(tanggal_min, tanggal_max),
        min_value=tanggal_min,
        max_value=tanggal_max
    )

    if isinstance(rentang, (tuple, list)) and len(rentang) == 2:

        tanggal_awal, tanggal_akhir = rentang

        if tanggal_awal > tanggal_akhir:
            st.sidebar.error("Tanggal awal harus sebelum tanggal akhir.")
            st.stop()

        data_filter = df[
            (df["tanggal_transaksi"].dt.date >= tanggal_awal) &
            (df["tanggal_transaksi"].dt.date <= tanggal_akhir)
        ].copy()

    else:
        st.sidebar.info("Pilih tanggal awal dan akhir.")
        st.stop()

else:

    data_filter = df.copy()


# Filter produk

st.sidebar.subheader("Filter Penjualan")

produk_tersedia = sorted(
    df["tipe_motor"].dropna().unique()
)

pilih_produk = st.sidebar.multiselect(
    "Tipe Motor",
    produk_tersedia,
    default=produk_tersedia
)

data_filter = data_filter[
    data_filter["tipe_motor"].isin(pilih_produk)
]


# Filter pembayaran

pembayaran_tersedia = sorted(
    df["metode_pembayaran"].dropna().unique()
)

pilih_pembayaran = st.sidebar.multiselect(
    "Metode Pembayaran",
    pembayaran_tersedia,
    default=pembayaran_tersedia
)

data_filter = data_filter[
    data_filter["metode_pembayaran"].isin(pilih_pembayaran)
]


# Filter wilayah

wilayah_tersedia = sorted(
    df["wilayah_kecamatan"].dropna().unique()
)

pilih_wilayah = st.sidebar.multiselect(
    "Wilayah Kecamatan",
    wilayah_tersedia,
    default=wilayah_tersedia
)

data_filter = data_filter[
    data_filter["wilayah_kecamatan"].isin(pilih_wilayah)
]


# Filter sales

sales_tersedia = sorted(
    df["kode_sales"].dropna().unique()
)

pilih_sales = st.sidebar.multiselect(
    "Kode Sales",
    sales_tersedia,
    default=sales_tersedia
)

data_filter = data_filter[
    data_filter["kode_sales"].isin(pilih_sales)
]


# =====================================================
# 6. VALIDASI FILTER
# =====================================================

if data_filter.empty:

    st.warning(
        "Tidak terdapat data pada kombinasi filter yang dipilih."
    )

    st.stop()


data = data_filter.copy()


# =====================================================
# 7. KPI UTAMA
# =====================================================

st.subheader("📊 Ringkasan Penjualan")

total_omzet = data["total_penjualan_rp"].sum()

jumlah_unit = len(data)

jumlah_transaksi = data["id_transaksi"].nunique()

rata_transaksi = (
    total_omzet / jumlah_transaksi
    if jumlah_transaksi > 0 else 0
)

total_diskon = data["diskon_rp"].sum()

total_laba = data[
    "estimasi_laba_kotor_simulasi_rp"
].sum()

margin = (
    total_laba / total_omzet * 100
    if total_omzet > 0 else 0
)

jumlah_pelanggan = data[
    "id_pelanggan_simulasi"
].nunique()


# Baris pertama KPI

k1, k2, k3, k4 = st.columns(4)

k1.metric(
    "Total Omzet",
    format_rupiah(total_omzet)
)

k2.metric(
    "Unit Terjual",
    f"{jumlah_unit:,} unit"
)

k3.metric(
    "Jumlah Transaksi",
    f"{jumlah_transaksi:,}"
)

k4.metric(
    "Rata-rata Transaksi",
    format_rupiah(rata_transaksi)
)


# Baris kedua KPI

k5, k6, k7, k8 = st.columns(4)

k5.metric(
    "Estimasi Laba Kotor",
    format_rupiah(total_laba)
)

k6.metric(
    "Estimasi Margin Kotor",
    format_persen(margin)
)

k7.metric(
    "Total Diskon",
    format_rupiah(total_diskon)
)

k8.metric(
    "Pelanggan",
    f"{jumlah_pelanggan:,}"
)

st.caption(
    "Catatan: laba kotor dan margin merupakan estimasi "
    "berdasarkan dataset simulasi, bukan laba aktual dealer."
)

st.divider()


# =====================================================
# 8. TAB DASHBOARD
# =====================================================

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Ringkasan",
    "🏍️ Produk & Pareto",
    "💳 Pembayaran",
    "📍 Wilayah & Sales",
    "📋 Data Transaksi"
])


# =====================================================
# TAB 1: RINGKASAN
# =====================================================

with tab1:

    st.subheader("Tren Penjualan")

    tren = (
        data.groupby(
            data["tanggal_transaksi"].dt.to_period("M")
        )
        .agg(
            omzet=("total_penjualan_rp", "sum"),
            unit=("id_transaksi", "count")
        )
        .reset_index()
    )

    tren["bulan"] = tren[
        "tanggal_transaksi"
    ].dt.strftime("%b %Y")

    c1, c2 = st.columns(2)

    with c1:

        fig = px.line(
            tren,
            x="bulan",
            y="omzet",
            markers=True,
            title="Tren Omzet Bulanan",
            text=None
        )

        fig.update_traces(
            hovertemplate="Bulan: %{x}<br>Omzet: Rp%{y:,.0f}<extra></extra>"
        )

        fig.update_layout(
            xaxis_title="Bulan",
            yaxis_title="Omzet (Rp)",
            hovermode="x unified"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:

        fig = px.bar(
            tren,
            x="bulan",
            y="unit",
            text_auto=True,
            title="Jumlah Unit Terjual Bulanan"
        )

        fig.update_layout(
            xaxis_title="Bulan",
            yaxis_title="Unit Terjual"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


    st.subheader("Ringkasan Komposisi Penjualan")

    c1, c2 = st.columns(2)

    with c1:

        metode = (
            data.groupby("metode_pembayaran")
            ["id_transaksi"]
            .nunique()
            .reset_index(name="jumlah")
        )

        fig = px.pie(
            metode,
            names="metode_pembayaran",
            values="jumlah",
            hole=0.45,
            title="Komposisi Transaksi"
        )

        fig.update_traces(
            textinfo="percent+label"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:

        produk_ringkas = (
            data.groupby("tipe_motor")
            ["id_transaksi"]
            .count()
            .reset_index(name="unit")
            .sort_values("unit", ascending=False)
            .head(7)
        )

        fig = px.bar(
            produk_ringkas,
            x="tipe_motor",
            y="unit",
            text_auto=True,
            title="7 Tipe Motor Terlaris"
        )

        fig.update_layout(
            xaxis_title="Tipe Motor",
            yaxis_title="Unit Terjual"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# =====================================================
# TAB 2: PRODUK DAN PARETO
# =====================================================

with tab2:

    st.subheader("Analisis Produk")

    produk = (
        data.groupby("tipe_motor")
        .agg(
            unit=("id_transaksi", "count"),
            omzet=("total_penjualan_rp", "sum"),
            diskon=("diskon_rp", "sum")
        )
        .reset_index()
        .sort_values("omzet", ascending=False)
    )

    c1, c2 = st.columns(2)

    with c1:

        fig = px.bar(
            produk.sort_values("unit"),
            x="unit",
            y="tipe_motor",
            orientation="h",
            text_auto=True,
            title="Unit Terjual per Tipe Motor"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:

        fig = px.bar(
            produk.sort_values("omzet"),
            x="omzet",
            y="tipe_motor",
            orientation="h",
            title="Omzet per Tipe Motor"
        )

        fig.update_traces(
            hovertemplate="%{y}<br>Omzet: Rp%{x:,.0f}<extra></extra>"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


    st.divider()

    st.subheader("Analisis Pareto Produk")

    pareto = produk.sort_values(
        "omzet",
        ascending=False
    ).copy()

    total_pareto = pareto["omzet"].sum()

    if total_pareto > 0:

        pareto["kontribusi"] = (
            pareto["omzet"] / total_pareto * 100
        )

        pareto["kumulatif"] = (
            pareto["kontribusi"].cumsum()
        )

        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=pareto["tipe_motor"],
                y=pareto["omzet"],
                name="Omzet",
                hovertemplate=(
                    "%{x}<br>Omzet: Rp%{y:,.0f}<extra></extra>"
                )
            )
        )

        fig.add_trace(
            go.Scatter(
                x=pareto["tipe_motor"],
                y=pareto["kumulatif"],
                name="Kumulatif",
                mode="lines+markers",
                yaxis="y2"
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
            title="Pareto Kontribusi Omzet Produk",
            xaxis_title="Tipe Motor",
            yaxis=dict(
                title="Omzet (Rp)"
            ),
            yaxis2=dict(
                title="Kumulatif (%)",
                overlaying="y",
                side="right",
                range=[0, 110]
            ),
            hovermode="x unified"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            pareto.rename(
                columns={
                    "tipe_motor": "Tipe Motor",
                    "unit": "Unit Terjual",
                    "omzet": "Omzet (Rp)",
                    "diskon": "Diskon (Rp)",
                    "kontribusi": "Kontribusi (%)",
                    "kumulatif": "Kumulatif (%)"
                }
            ).round(2),
            use_container_width=True,
            hide_index=True
        )


    st.divider()

    st.subheader("Analisis Varian dan Warna")

    c1, c2 = st.columns(2)

    with c1:

        varian = (
            data.groupby("varian")
            .size()
            .reset_index(name="unit")
            .sort_values("unit", ascending=False)
        )

        fig = px.bar(
            varian,
            x="varian",
            y="unit",
            title="Penjualan berdasarkan Varian",
            text_auto=True
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:

        warna = (
            data.groupby("warna")
            .size()
            .reset_index(name="unit")
            .sort_values("unit", ascending=False)
        )

        fig = px.pie(
            warna,
            names="warna",
            values="unit",
            hole=0.4,
            title="Komposisi Warna Motor"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# =====================================================
# TAB 3: PEMBAYARAN
# =====================================================

with tab3:

    st.subheader("Analisis Metode Pembayaran")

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

    c1, c2 = st.columns(2)

    with c1:

        fig = px.pie(
            pembayaran,
            names="metode_pembayaran",
            values="transaksi",
            hole=0.45,
            title="Proporsi Jumlah Transaksi"
        )

        fig.update_traces(
            textinfo="percent+label"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:

        fig = px.bar(
            pembayaran,
            x="metode_pembayaran",
            y="omzet",
            text_auto=True,
            title="Omzet berdasarkan Pembayaran"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


    st.divider()

    st.subheader("Informasi Pembiayaan")

    st.dataframe(
        pembayaran.rename(
            columns={
                "metode_pembayaran": "Metode Pembayaran",
                "transaksi": "Jumlah Transaksi",
                "omzet": "Omzet (Rp)",
                "uang_muka": "Uang Muka (Rp)",
                "pembiayaan": "Sisa Pembiayaan (Rp)"
            }
        ),
        use_container_width=True,
        hide_index=True
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "Total Uang Muka",
        format_rupiah(data["uang_muka_rp"].sum())
    )

    c2.metric(
        "Total Sisa Pembiayaan",
        format_rupiah(data["sisa_pembiayaan_rp"].sum())
    )


# =====================================================
# TAB 4: WILAYAH DAN SALES
# =====================================================

with tab4:

    st.subheader("Analisis Penjualan Wilayah")

    wilayah = (
        data.groupby("wilayah_kecamatan")
        .agg(
            unit=("id_transaksi", "count"),
            omzet=("total_penjualan_rp", "sum")
        )
        .reset_index()
        .sort_values("omzet", ascending=False)
    )

    c1, c2 = st.columns(2)

    with c1:

        fig = px.bar(
            wilayah.sort_values("unit"),
            x="unit",
            y="wilayah_kecamatan",
            orientation="h",
            text_auto=True,
            title="Unit Terjual per Kecamatan"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:

        fig = px.pie(
            wilayah,
            names="wilayah_kecamatan",
            values="omzet",
            hole=0.4,
            title="Kontribusi Omzet Wilayah"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


    st.divider()

    st.subheader("Kinerja Sales")

    sales = (
        data.groupby("kode_sales")
        .agg(
            transaksi=("id_transaksi", "nunique"),
            omzet=("total_penjualan_rp", "sum"),
            unit=("id_transaksi", "count")
        )
        .reset_index()
        .sort_values("omzet", ascending=False)
    )

    fig = px.bar(
        sales.sort_values("omzet"),
        x="omzet",
        y="kode_sales",
        orientation="h",
        text_auto=True,
        title="Omzet berdasarkan Kode Sales"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        sales.rename(
            columns={
                "kode_sales": "Kode Sales",
                "transaksi": "Jumlah Transaksi",
                "omzet": "Omzet (Rp)",
                "unit": "Unit Terjual"
            }
        ),
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# TAB 5: DATA TRANSAKSI
# =====================================================

with tab5:

    st.subheader("Data Transaksi Penjualan")

    kolom_cari = st.text_input(
        "Cari transaksi, tipe motor, wilayah, atau kode sales"
    )

    tabel = data.copy()

    if kolom_cari:

        mask = tabel.astype(str).apply(
            lambda kolom: kolom.str.contains(
                kolom_cari,
                case=False,
                na=False
            )
        ).any(axis=1)

        tabel = tabel[mask]


    st.write(
        f"Menampilkan {len(tabel):,} baris transaksi"
    )

    st.dataframe(
        tabel.sort_values(
            "tanggal_transaksi",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    csv = tabel.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "⬇️ Unduh Data Hasil Filter",
        data=csv,
        file_name="data_penjualan_dealer.csv",
        mime="text/csv"
    )


# =====================================================
# 9. FOOTER
# =====================================================

st.divider()

st.caption(
    "DEALER LATIHAN | Dashboard Analisis dan Visualisasi "
    "Data Penjualan Sepeda Motor | Dataset Simulasi 2026"
)
