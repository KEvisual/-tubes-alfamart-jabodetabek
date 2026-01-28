import requests
import streamlit as st
from bs4 import BeautifulSoup
import pandas as pd
import re
import matplotlib.pyplot as plt
import folium
from streamlit_folium import st_folium
import random

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="Analisis Spasial Alfamart Jabodetabek", layout="wide")

st.title("🏪 Analisis Spasial & Pemetaan Retail Alfamart")
st.markdown("""
Aplikasi ini melakukan *web scraping* untuk memetakan sebaran cabang Alfamart di wilayah Jabodetabek 
guna mendukung optimalisasi strategi jangkauan konsumen[cite: 16].
""")

# --- 1. FUNGSI SCRAPING & PENGOLAHAN DATA ---
@st.cache_data
def scrape_alfamart_data():
    results = []
    # URL Sumber Data Tugas Besar [cite: 78]
    url = "https://branchlessbanking.cimbniaga.co.id/alamat-alfamart"
    
    try:
        res = requests.get(url, timeout=10)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, 'html.parser')
            # Scraping baris tabel [cite: 103]
            rows = soup.select("div.entry-content table tbody tr")[1:]
            
            for row in rows:
                tds = row.find_all("td")
                if len(tds) >= 3:
                    nama = tds[1].text.strip()
                    alamat = tds[2].text.strip()
                    
                    # Ekstraksi nama kota dari alamat [cite: 28]
                    parts = [p.strip() for p in alamat.split(',')]
                    # Logika pembersihan kota [cite: 28]
                    kota_raw = parts[-2] if len(parts) > 2 else (parts[1] if len(parts) == 2 else parts[0])
                    kota_clean = re.sub(r'\s*\d+.*$', '', kota_raw).strip().lower()
                    
                    # Klasifikasi wilayah Jabodetabek [cite: 25]
                    if 'jakarta' in kota_clean: kota = 'Jakarta'
                    elif 'bogor' in kota_clean: kota = 'Bogor'
                    elif 'depok' in kota_clean: kota = 'Depok'
                    elif 'tangerang' in kota_clean: kota = 'Tangerang'
                    elif 'bekasi' in kota_clean: kota = 'Bekasi'
                    else: continue # Filter data agar hanya Jabodetabek [cite: 28]
                    
                    results.append({"Nama Toko": nama, "Alamat": alamat, "Kota": kota})
    except Exception as e:
        st.error(f"Terjadi kesalahan saat scraping: {e}")
        
    return pd.DataFrame(results)

# Eksekusi Scraping
with st.spinner("Sedang melakukan scraping data Alfamart..."):
    df_books = scrape_alfamart_data()

# --- 2. TAMPILAN DATA & DOWNLOAD ---
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📋 Dataset Hasil Scraping")
    st.dataframe(df_books, use_container_width=True)
    st.write(f"Total data ditemukan: **{len(df_books)}** cabang[cite: 87].")

with col2:
    st.subheader("📍 Ringkasan per Kota")
    kota_counts = df_books['Kota'].value_counts().reset_index()
    kota_counts.columns = ['Kota', 'Jumlah']
    st.table(kota_counts)
    
    # Fitur Download CSV
    st.write("---")
    csv_data = df_books.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Dataset (CSV)",
        data=csv_data,
        file_name='data_alfamart_jabodetabek.csv',
        mime='text/csv',
        use_container_width=True
    )

# --- 3. VISUALISASI DIAGRAM BATANG ---
st.divider()
st.subheader("📈 Visualisasi Distribusi Cabang")
# Visualisasi data tiap field sebagai pengambil keputusan [cite: 98]
fig, ax = plt.subplots(figsize=(10, 5))
# Acak urutan agar visualisasi dinamis
kota_counts_plot = kota_counts.sample(frac=1)
colors = ['#ff4b4b', '#ff9f4b', '#f4d03f', '#2ecc71', '#3498db']

bars = ax.bar(kota_counts_plot['Kota'], kota_counts_plot['Jumlah'], color=colors)

# Tambahkan label angka di atas batang
for bar in bars:
    yval = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, yval + 1, yval, ha='center', va='bottom', fontweight='bold')

ax.set_ylabel('Jumlah Cabang')
ax.set_title('Perbandingan Jumlah Cabang Alfamart di Jabodetabek [cite: 29]')
st.pyplot(fig)

# --- 4. GEOGRAPHIC INFORMATION SYSTEM (GIS) ---
st.divider()
st.subheader("🗺️ Pemetaan Spasial Lokasi Ritel (GIS)")
st.write("Visualisasi sebaran spasial untuk optimalisasi jangkauan konsumen[cite: 23, 105].")

# Koordinat Pusat Kota untuk keperluan visualisasi
coords = {
    'Jakarta': [-6.2088, 106.8456],
    'Bogor': [-6.5971, 106.8060],
    'Depok': [-6.4025, 106.7942],
    'Tangerang': [-6.1783, 106.6319],
    'Bekasi': [-6.2383, 106.9756]
}

m = folium.Map(location=[-6.2088, 106.8456], zoom_start=10)

# Ambil sampel data untuk ditampilkan di peta (agar tidak lag)
df_sample = df_books.sample(min(150, len(df_books)))
for _, row in df_sample.iterrows():
    base_coord = coords.get(row['Kota'], [-6.2088, 106.8456])
    # Jittering: menambahkan sedikit nilai acak agar titik tidak menumpuk tepat di satu koordinat kota
    lat = base_coord[0] + random.uniform(-0.07, 0.07)
    lon = base_coord[1] + random.uniform(-0.07, 0.07)
    
    folium.Marker(
        location=[lat, lon],
        popup=f"<b>{row['Nama Toko']}</b><br>{row['Alamat']}",
        tooltip=row['Nama Toko'],
        icon=folium.Icon(color='red', icon='shopping-cart', prefix='fa')
    ).add_to(m)

st_folium(m, width=1100, height=500)
st.caption("Marker menunjukkan lokasi estimasi cabang di tiap wilayah administratif[cite: 25].")