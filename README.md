# AirWatch: Beijing Air Quality Analytics Dashboard

Dashboard Streamlit untuk menganalisis pola polusi udara di Beijing (Maret 2013 - Februari 2017) dari 12 stasiun pemantauan. Fokus analisis mencakup konsentrasi PM2.5 per musim dan stasiun, korelasi dengan faktor meteorologi, serta pengelompokan kategori kualitas udara.

Live Demo: https://le4rn132.streamlit.app/

## Fitur Utama

- Toggle tema gelap / terang sinkron untuk UI, tabel, dan grafik Matplotlib/Seaborn
- Filter multi-stasiun dan musim dengan penanganan kondisi filter kosong
- Ringkasan metrik PM2.5, PM10, CO, stasiun aktif, dan persentase jam di atas ambang 75 µg/m³ (China GB 3095 Grade II 24-jam)
- Grafik rata-rata PM2.5 per musim dan per stasiun
- Heatmap korelasi antar polutan dan variabel cuaca serta analisis kecepatan angin
- Tabel kategori kualitas udara per stasiun dan ringkasan dinamis mengikuti filter aktif

## Tech Stack

- Python
- Pandas (`2.2.2`) & NumPy
- Matplotlib & Seaborn
- Streamlit

## Dataset

Beijing Multi-Site Air Quality Dataset (12 stasiun, Maret 2013 - Februari 2017).

Variabel: `PM2.5`, `PM10`, `SO2`, `NO2`, `CO`, `O3`, `TEMP`, `PRES`, `DEWP`, `RAIN`, `WSPM`, `station`, `season`.

Catatan ambang batas: garis acuan grafik menggunakan standar China GB 3095 Grade II 24-jam (`75 µg/m³`). Panduan WHO 2021 24-jam untuk PM2.5 adalah `15 µg/m³`.

## Cara Menjalankan Lokal

```bash
git clone https://github.com/ARQ31/airwatch-beijing-air-quality-dashboard.git
cd airwatch-beijing-air-quality-dashboard
pip install -r requirements.txt
streamlit run dashboard.py
```

## Struktur Proyek

```text
airwatch-beijing-air-quality-dashboard/
├── data/
│   └── PRSA_Data_*.csv (12 stasiun)
├── dashboard.py
├── main_data.csv
├── requirements.txt
└── README.md
```

## Penulis

**Ariq Marwan Permana (ARQ31)**
