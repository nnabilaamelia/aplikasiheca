import streamlit as st
import pandas as pd
import altair as alt  # Library untuk grafik canggih

# --- PENTING: Konfigurasi Halaman ---
st.set_page_config(
    page_title="HECA - Cost Analyzer",
    page_icon="🚜",
    layout="wide"
)


# --- FUNGSI 1: Sidebar Input (Sisi Keuangan) ---


def tampilkan_sidebar():
    with st.sidebar:
        st.header("⚙️ HECA - ")

        # 1. Harga Solar
        st.subheader("1. Bahan Bakar")
        harga_solar = st.number_input(
            "Harga Solar (Rp/Liter)",
            min_value=0, value=18500, step=500, format="%d"
        )

        # 2. GANTI EMISI JADI INI: Biaya Maintenance
        st.subheader("2. Operasional Lain")
        st.info("Biaya ganti oli, ban, grease, & servis.")
        biaya_maint = st.number_input(
            "Est. Maintenance (Rp/Jam)",
            min_value=0,
            value=25000,
            step=5000,
            format="%d",
            help="Rata-rata biaya perawatan per jam operasi."
        )

        # 3. Target Anggaran
        st.write("---")
        st.subheader("3. Limit Anggaran")
        anggaran = st.number_input(
            "Pagu Anggaran Harian (Rp)",
            min_value=0,
            value=50000000,
            step=1000000,
            format="%d"
        )

        return harga_solar, biaya_maint, anggaran

# --- FUNGSI 2: Form Input Alat ---


def form_input_alat():
    with st.form(key='form_input_alat'):
        st.subheader("📝 Input Data Unit Alat Berat")
        st.write("Masukkan rencana kerja alat berat hari ini:")

        list_alat = ["Dump Truck", "Excavator",
                     "Bulldozer", "Wheel Loader", "Grader"]
        data_input = []

        for alat in list_alat:
            st.markdown(f"**🔹 {alat}**")
            c1, c2, c3 = st.columns(3)

            with c1:
                konsumsi = st.number_input(
                    f"Konsumsi Solar (L/Jam)", min_value=0.0, key=f"k_{alat}")
            with c2:
                jam_kerja = st.number_input(
                    f"Jam Operasi (Jam)", min_value=0.0, key=f"jk_{alat}")
            with c3:
                jumlah_unit = st.number_input(
                    f"Jumlah Unit", min_value=0, key=f"ju_{alat}")

            if jumlah_unit > 0:
                data_input.append({
                    "Jenis Alat": alat,
                    "Konsumsi BBM": konsumsi,
                    "Jam Kerja": jam_kerja,
                    "Jumlah Unit": jumlah_unit
                })
            st.write("---")

        tombol = st.form_submit_button(
            "🚀 Hitung Realisasi Anggaran", type="primary")
        return tombol, data_input

# --- FUNGSI 3: Perhitungan (Logic Baru) ---


def hitung_keuangan(data_mentah, harga_solar, biaya_maint_per_jam):
    hasil = []
    tot_biaya_bbm = 0
    tot_biaya_maint = 0
    tot_biaya_total = 0

    for item in data_mentah:
        # Hitung Fisik
        total_jam_alat = item["Jam Kerja"] * item["Jumlah Unit"]
        total_liter_alat = item["Konsumsi BBM"] * total_jam_alat

        # Hitung Rupiah
        biaya_bbm = total_liter_alat * harga_solar
        biaya_maint = total_jam_alat * biaya_maint_per_jam  # Fitur Pengganti Emisi
        biaya_total_alat = biaya_bbm + biaya_maint

        # Akumulasi
        tot_biaya_bbm += biaya_bbm
        tot_biaya_maint += biaya_maint
        tot_biaya_total += biaya_total_alat

        hasil.append({
            "Jenis Alat": item["Jenis Alat"],
            "Unit": item["Jumlah Unit"],
            "Jam Total": total_jam_alat,
            "Biaya Solar (Rp)": biaya_bbm,
            "Biaya Maint. (Rp)": biaya_maint,
            "Total Biaya (Rp)": biaya_total_alat
        })

    return hasil, tot_biaya_bbm, tot_biaya_maint, tot_biaya_total

# --- FUNGSI 4: Dashboard Keuangan ---


def tampilkan_dashboard(df, b_bbm, b_maint, b_total, anggaran):
    st.success("✅ Perhitungan Selesai!")

    # --- BAGIAN 1: STATUS ANGGARAN (Paling Penting) ---
    st.subheader("💸 Realisasi vs Anggaran")

    selisih = anggaran - b_total
    persen = (b_total / anggaran * 100) if anggaran > 0 else 0

    # Progress Bar Canggih
    col_kiri, col_kanan = st.columns([3, 1])
    with col_kiri:
        st.write(f"Penyerapan Anggaran: **{persen:.1f}%**")
        warna_bar = "red" if persen > 100 else "green"
        # Logika bar supaya tidak error kalau > 100%
        nilai_bar = min(persen/100, 1.0)

        if persen > 100:
            st.progress(nilai_bar, text="⚠️ OVER BUDGET (MELEBIHI PAGU)")
        else:
            st.progress(nilai_bar, text="✅ AMAN (UNDER BUDGET)")

    with col_kanan:
        if selisih >= 0:
            st.metric("Sisa Dana", f"Rp {selisih:,.0f}")
        else:
            st.metric("Defisit / Kurang",
                      f"Rp {abs(selisih):,.0f}", delta_color="inverse")

    st.divider()

    # --- BAGIAN 2: RINGKASAN BIAYA ---
    k1, k2, k3 = st.columns(3)
    k1.metric("Total Pengeluaran", f"Rp {b_total:,.0f}")
    k2.metric("Porsi Biaya Solar", f"Rp {b_bbm:,.0f}")
    k3.metric("Porsi Maintenance",
              f"Rp {b_maint:,.0f}", help="Oli, Ban, Sparepart")

    # --- BAGIAN 3: GRAFIK PIE & BAR (Fitur Baru) ---
    st.subheader("📊 Analisis Komponen Biaya")
    tab1, tab2 = st.tabs(["🍰 Komposisi Biaya", "🚜 Perbandingan Alat"])

    with tab1:
        # Membuat Data untuk Pie Chart
        data_pie = pd.DataFrame({
            'Kategori': ['Biaya Solar', 'Biaya Maintenance'],
            'Nilai': [b_bbm, b_maint]
        })
        # Pie Chart Interaktif
        chart_pie = alt.Chart(data_pie).mark_arc(innerRadius=50).encode(
            theta=alt.Theta(field="Nilai", type="quantitative"),
            color=alt.Color(field="Kategori", type="nominal"),
            tooltip=["Kategori", alt.Tooltip("Nilai", format=",.0f")]
        )
        st.altair_chart(chart_pie, use_container_width=True)
        st.caption(
            "Grafik ini menunjukkan seberapa besar uang habis untuk Solar vs Perawatan.")

    with tab2:
        # Grafik Batang per Alat
        st.bar_chart(df, x="Jenis Alat", y="Total Biaya (Rp)")

    # --- BAGIAN 4: TABEL DETAIL ---
    st.subheader("📋 Rincian Keuangan Per Unit")
    st.dataframe(
        df.style.format({
            "Biaya Solar (Rp)": "Rp {:,.0f}",
            "Biaya Maint. (Rp)": "Rp {:,.0f}",
            "Total Biaya (Rp)": "Rp {:,.0f}",
            "Jam Total": "{:,.1f} Jam"
        }).background_gradient(subset=["Total Biaya (Rp)"], cmap="Reds"),
        use_container_width=True
    )

# --- PROGRAM UTAMA ---


def main():
    st.title("🚜 HECA")
    st.header("Heavy Equipment Cost Analyzer")
    st.markdown(("""
        "**HECA** is a comprehensive solution for **mining fleet management**. Designed to calculate **operational costs ** and monitor **daily budget health** to prevent financial leakage.
    """))

    # Ambil data
    h_solar, b_maint, anggaran = tampilkan_sidebar()
    tombol, data_mentah = form_input_alat()

    if tombol:
        if not data_mentah:
            st.error("⚠️ Data alat kosong. Masukkan minimal 1 alat.")
        else:
            df_hasil, b_bbm, b_maint, b_total = hitung_keuangan(
                data_mentah, h_solar, b_maint)
            tampilkan_dashboard(pd.DataFrame(df_hasil),
                                b_bbm, b_maint, b_total, anggaran)


if __name__ == "__main__":
    main()
