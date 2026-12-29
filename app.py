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
    """Samakan nama kecamatan pada Excel dengan nama di GeoJSON."""
    if pd.isna(nama):
        return None

    nama = str(nama).strip().upper()
    nama = nama.replace("KECAMATAN ", "")
    nama = nama.replace("KEC. ", "")
    nama = nama.replace("KEC.", "")
    nama = " ".join(nama.split())

    return f"KEC. {nama}" if nama else None
