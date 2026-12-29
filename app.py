
import streamlit as st
import pandas as pd

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================

st.set_page_config(
    page_title="Dealer Latihan",
    page_icon="🏍️",
    layout="wide"
)

# ==========================================
# 2. JUDUL DASHBOARD
# ==========================================

st.title("🏍️ Dashboard Penjualan Dealer")

st.write(
    "Dashboard Analisis dan Visualisasi "
    "Data Penjualan Sepeda Motor"
)

st.divider()

# ==========================================
# 3. MEMBACA DATA EXCEL
# ==========================================

nama_file = "data_penjualan_dealer.xlsx"

try:
    df = pd.read_excel(
        nama_file,
        sheet_name="Transaksi_Selesai"
    )

    st.success("Data penjualan berhasil dimuat!")

except FileNotFoundError:
    st.error(
        "File Excel tidak ditemukan. "
        "Pastikan file sudah diunggah ke GitHub."
    )
    st.stop()

except Exception as e:
    st.error(f"Terjadi kesalahan: {e}")
    st.stop()

# ==========================================
# 4. PERSIAPAN DATA
# ==========================================

df["tanggal_transaksi"] = pd.to_datetime(
    df["tanggal_transaksi"],
    errors="coerce"
)

df["total_penjualan_rp"] = pd.to_numeric(
    df["total_penjualan_rp"],
    errors="coerce"
)

df = df.dropna(
    subset=["tanggal_transaksi", "total_penjualan_rp"]
)

# ==========================================
# 5. RINGKASAN DATA
# ==========================================

st.subheader("Ringkasan Data Penjualan")

jumlah_transaksi = df["id_transaksi"].nunique()

total_unit = len(df)

total_omzet = df["total_penjualan_rp"].sum()

rata_rata = (
    total_omzet / jumlah_transaksi
    if jumlah_transaksi > 0
    else 0
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Jumlah Transaksi",
    f"{jumlah_transaksi:,}"
)

col2.metric(
    "Unit Terjual",
    f"{total_unit:,}"
)

col3.metric(
    "Total Omzet",
    f"Rp{total_omzet:,.0f}"
)

col4.metric(
    "Rata-rata Transaksi",
    f"Rp{rata_rata:,.0f}"
)

st.divider()

# ==========================================
# 6. MENAMPILKAN DATA PENJUALAN
# ==========================================

st.subheader("Tabel Data Penjualan")

st.write(
    "Berikut merupakan data transaksi "
    "penjualan sepeda motor yang digunakan."
)

st.dataframe(
    df,
    use_container_width=True,
    hide_index=True
)

# ==========================================
# 7. INFORMASI DATA
# ==========================================

st.divider()

st.subheader("Informasi Dataset")

col1, col2 = st.columns(2)

with col1:
    st.write("**Jumlah baris data:**", len(df))

with col2:
    st.write("**Jumlah kolom data:**", len(df.columns))

st.caption(
    "Catatan: Dashboard ini menggunakan "
    "dataset simulasi penjualan dealer."
)
