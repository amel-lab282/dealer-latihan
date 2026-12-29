
import streamlit as st

# Konfigurasi halaman
st.set_page_config(
    page_title="Dealer Latihan",
    page_icon="🏍️",
    layout="wide"
)

# Judul dashboard
st.title("🏍️ Dashboard Penjualan Dealer")

# Deskripsi
st.write(
    "Dashboard Analisis dan Visualisasi "
    "Data Penjualan Sepeda Motor"
)

st.divider()

st.subheader("Selamat Datang!")

st.write(
    "Dashboard ini digunakan untuk "
    "menganalisis data penjualan sepeda motor."
)
