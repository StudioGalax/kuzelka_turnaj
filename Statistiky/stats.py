import streamlit as st
import pandas as pd
import json
import os
import math
import numpy as np
import streamlit.components.v1 as components
import re
import plotly.express as px
import plotly.graph_objects as go

# --- KONFIGURACE STRÁNKY ---
st.set_page_config(page_title="Statistiky kuželkářského turnaje", layout="wide")

# --- GLOBÁLNÍ CSS PRO TABULKY A METRIKY ---
st.markdown("""
    <style>
    /* Zebra efekt pro všechny tabulky */
    div[data-testid="stDataFrame"] table tr:nth-of-type(even) {
        background-color: #f0f2f6 !important;
    }
    
    /* Vynucení barvy textu pro lepší čitelnost */
    div[data-testid="stDataFrame"] table tr {
        color: #000000 !important;
    }

    /* Přehledné a kompaktní statistické karty / metriky */
    div[data-testid="stMetric"] {
        background-color: #f8f9fa;
        padding: 8px 12px;
        border-radius: 8px;
        border: 1px solid #e2e8f0;
    }
    div[data-testid="stMetricValue"] {
        font-size: 19px !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetricLabel"] {
        font-size: 13px !important;
        font-weight: 500 !important;
        color: #4a5568 !important;
    }
    div[data-testid="stMetricDelta"] {
        font-size: 12px !important;
    }
    </style>
""", unsafe_allow_html=True)

# --- KONFIGURACE CESTY K DATŮM ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if os.path.exists('Historie_turnaju_json'):
    DATA_FOLDER = 'Historie_turnaju_json'
elif os.path.exists(os.path.join(os.path.dirname(BASE_DIR), 'Historie_turnaju_json')):
    DATA_FOLDER = os.path.join(os.path.dirname(BASE_DIR), 'Historie_turnaju_json')
elif os.path.exists(os.path.join(BASE_DIR, 'Historie_turnaju_json')):
    DATA_FOLDER = os.path.join(BASE_DIR, 'Historie_turnaju_json')
else:
    DATA_FOLDER = 'Historie_turnaju_json'

# --- FUNKCE ---
def load_hraci_mapping():
    csv_path = os.path.join(os.path.dirname(BASE_DIR), "hraci.csv")
    if not os.path.exists(csv_path):
        csv_path = os.path.join(BASE_DIR, "hraci.csv")
    
    name_to_id = {}
    id_to_name = {}
    if os.path.exists(csv_path):
        try:
            df = pd.read_csv(csv_path)
            for _, r in df.iterrows():
                p_id = int(r["ID"])
                p_name = str(r["Jméno"]).strip()
                name_to_id[p_name.lower()] = p_id
                id_to_name[p_id] = p_name
        except Exception:
            pass
    return name_to_id, id_to_name

def display_table(df, sort_by, columns, max_rows=10):
    if df.empty: return
    
    # KONTROLA a řazení:
    if sort_by != 'Průměr na hod' and 'Průměr na hod' in df.columns:
        df = df.sort_values(by=[sort_by, 'Průměr na hod'], ascending=[False, False]).copy()
    elif sort_by == 'Průměr na hod' and 'Liga Body' in df.columns:
        df = df.sort_values(by=['Průměr na hod', 'Liga Body'], ascending=[False, False]).copy()
    else:
        df = df.sort_values(by=[sort_by], ascending=[False]).copy()
    
    df['Pořadí'] = df[sort_by].rank(method='min', ascending=False).astype(int)
    
    # Mapování názvů sloupců (pokud bylo předáno 'Ø/hod' místo 'Průměr na hod')
    col_mapping = {'Ø/hod': 'Průměr na hod'}
    actual_cols = [col_mapping.get(c, c) for c in columns]
    
    cols_to_show = ['Pořadí'] + [c for c in actual_cols if c in df.columns]
    df_show = df[cols_to_show].copy()
    
    # Formátování
    if 'Liga Body' in df_show.columns:
        df_show['Liga Body'] = (df_show['Liga Body'] / 10).round(1)
    if 'Průměr na hod' in df_show.columns:
        df_show['Průměr na hod'] = df_show['Průměr na hod'].round(2)
    if 'Max' in df_show.columns:
        df_show['Max'] = df_show['Max'].round(0)

    # Přejmenování pro hezčí tabulku
    rename_map = {'Pořadí': '', 'Průměr na hod': 'Ø/hod'}
    df_show = df_show.rename(columns=rename_map)

    # Výpočet výšky (max 10 hráčů viditelných, pak rolování)
    row_count = len(df_show)
    visible_rows = min(row_count, max_rows)
    container_max_height = 42 + max_rows * 37
    calc_height = 42 + visible_rows * 37 + 10
    iframe_height = min(calc_height, container_max_height + 15)

    # HTML generování
    html_table = df_show.to_html(index=False, classes='table-zebra', border=0, escape=False)
    
    html_content = f"""
    <style>
        body {{ margin: 0; padding: 0; background-color: #ffffff; color: #1a202c; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
        .table-zebra {{ width: 100%; border-collapse: collapse; table-layout: auto; font-size: 14px; color: #1a202c; }}
        .table-zebra tr:nth-of-type(even) {{ background-color: #f7fafc; }}
        .table-zebra tr:nth-of-type(odd) {{ background-color: #ffffff; }}
        .table-zebra th, .table-zebra td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; white-space: nowrap; text-align: left; color: #1a202c; }}
        .table-zebra th:first-child, .table-zebra td:first-child {{ width: 30px; text-align: center; font-weight: bold; }}
        .table-zebra th:nth-child(n+3), .table-zebra td:nth-child(n+3) {{ text-align: center; }}
        .table-zebra th {{ border-bottom: 2px solid #cbd5e0; background-color: #edf2f7; color: #2d3748; font-weight: 600; position: sticky; top: 0; z-index: 1; }}
        .scroll-container {{ max-height: {container_max_height}px; overflow-y: auto; border: 1px solid #e2e8f0; border-radius: 6px; }}
    </style>
    <div class="scroll-container">{html_table}</div>
    """
    components.html(html_content, height=iframe_height)

def get_rekordy(hledany_limit):
    vsechna_data = []
    
    # Projdeme všechny turnajové soubory
    for filename in os.listdir(DATA_FOLDER):
        if filename.endswith(".json"):
            # 1. Datum z názvu
            match = re.search(r'\d{4}-\d{2}-\d{2}', filename)
            datum = match.group(0) if match else "Neznámé"
            
            with open(os.path.join(DATA_FOLDER, filename), 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # 2. TADY JE TO TŘÍDĚNÍ PODLE TOHO TVÉHO KLÍČE NA KONCI
                if data.get("limit_hodu") == hledany_limit:
                    for team, hraci in data.get("teams", {}).items():
                        for jmeno, body_list in hraci.items():
                            for b in body_list:
                                vsechna_data.append({
                                    "Jméno": jmeno,
                                    "Max": b,
                                    "Datum": datum
                                })
    
    df = pd.DataFrame(vsechna_data)
    if df.empty: return pd.DataFrame(columns=["Jméno", "Max", "Datum"])
    
    # 3. Seřadíme a vezmeme Top 10
    return df.sort_values('Max', ascending=False).head(10)
    


def get_all_tournaments():
    turnaje = []
    if os.path.exists(DATA_FOLDER):
        for filename in os.listdir(DATA_FOLDER):
            if filename.endswith(".json"):
                filepath = os.path.join(DATA_FOLDER, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    match = re.search(r'(\d{4})-(\d{2})-(\d{2})', filename)
                    if match:
                        year, month, day = match.groups()
                        datum_format = f"{day}. {month}. {year}"
                        sort_key = f"{year}-{month}-{day}"
                    else:
                        datum_format = filename.replace('.json', '')
                        sort_key = filename
                    
                    limit = data.get("limit_hodu", 15)
                    teams = data.get("teams", {})
                    pocet_hracu = sum(len(p) for p in teams.values())
                    pocet_tymu = len(teams)
                    
                    turnaje.append({
                        "filename": filename,
                        "filepath": filepath,
                        "datum_format": datum_format,
                        "sort_key": sort_key,
                        "limit_hodu": limit,
                        "pocet_tymu": pocet_tymu,
                        "pocet_hracu": pocet_hracu,
                        "data": data
                    })
                except Exception:
                    continue
    turnaje.sort(key=lambda x: x["sort_key"], reverse=True)
    return turnaje

def display_tournament_table(df, max_rows=10):
    if df.empty: return
    
    row_count = len(df)
    visible_rows = min(row_count, max_rows)
    container_max_height = 42 + max_rows * 37
    calc_height = 42 + visible_rows * 37 + 10
    iframe_height = min(calc_height, container_max_height + 15)

    html_table = df.to_html(index=False, classes='table-zebra-turnaj', border=0, escape=False)
    
    html_content = f"""
    <style>
        body {{ margin: 0; padding: 0; background-color: #ffffff; color: #1a202c; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
        .table-zebra-turnaj {{ width: 100%; border-collapse: collapse; table-layout: auto; font-size: 14px; color: #1a202c; }}
        .table-zebra-turnaj tr:nth-of-type(even) {{ background-color: #f7fafc; }}
        .table-zebra-turnaj tr:nth-of-type(odd) {{ background-color: #ffffff; }}
        .table-zebra-turnaj th, .table-zebra-turnaj td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; white-space: nowrap; text-align: center; color: #1a202c; }}
        .table-zebra-turnaj th:nth-child(2), .table-zebra-turnaj td:nth-child(2),
        .table-zebra-turnaj th:nth-child(3), .table-zebra-turnaj td:nth-child(3) {{ text-align: left; }}
        .table-zebra-turnaj th:first-child, .table-zebra-turnaj td:first-child {{ width: 35px; text-align: center; font-weight: bold; }}
        .table-zebra-turnaj th {{ border-bottom: 2px solid #cbd5e0; background-color: #edf2f7; color: #2d3748; font-weight: 600; position: sticky; top: 0; z-index: 1; }}
        .scroll-container {{ max-height: {container_max_height}px; overflow-y: auto; border: 1px solid #e2e8f0; border-radius: 6px; }}
    </style>
    <div class="scroll-container">{html_table}</div>
    """
    components.html(html_content, height=iframe_height)

def display_custom_styled_table(df, max_rows=10, left_cols=(2,)):
    if df.empty: return
    
    row_count = len(df)
    visible_rows = min(row_count, max_rows)
    container_max_height = 42 + max_rows * 37
    calc_height = 42 + visible_rows * 37 + 10
    iframe_height = min(calc_height, container_max_height + 15)

    html_table = df.to_html(index=False, classes='table-zebra-styled', border=0, escape=False)
    
    left_align_css = ""
    for c_idx in left_cols:
        left_align_css += f".table-zebra-styled th:nth-child({c_idx}), .table-zebra-styled td:nth-child({c_idx}) {{ text-align: left; }}\n"

    html_content = f"""
    <style>
        body {{ margin: 0; padding: 0; background-color: #ffffff; color: #1a202c; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
        .table-zebra-styled {{ width: 100%; border-collapse: collapse; table-layout: auto; font-size: 14px; color: #1a202c; }}
        .table-zebra-styled tr:nth-of-type(even) {{ background-color: #f7fafc; }}
        .table-zebra-styled tr:nth-of-type(odd) {{ background-color: #ffffff; }}
        .table-zebra-styled th, .table-zebra-styled td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; white-space: nowrap; text-align: center; color: #1a202c; }}
        {left_align_css}
        .table-zebra-styled th:first-child, .table-zebra-styled td:first-child {{ width: 35px; text-align: center; font-weight: bold; }}
        .table-zebra-styled th {{ border-bottom: 2px solid #cbd5e0; background-color: #edf2f7; color: #2d3748; font-weight: 600; position: sticky; top: 0; z-index: 1; }}
        .scroll-container {{ max-height: {container_max_height}px; overflow-y: auto; border: 1px solid #e2e8f0; border-radius: 6px; }}
    </style>
    <div class="scroll-container">{html_table}</div>
    """
    components.html(html_content, height=iframe_height)

def vypocitat_pokerove_body(body, umisteni, pocet_hracu):
    # Vyvážený pozvolný pokles bodů dle umístění (1. místo = dělitel 1.0, 2. místo = 1.16, 3. místo = 1.29 atd.)
    divisor = math.log(umisteni + 3, 2) / 2.0
    return math.sqrt(pocet_hracu) * (body / divisor)

def generate_comparison_table(hrac1, hrac2, df_final, filtr_hodu="Všechny formáty"):
    h1 = df_final[df_final['Jméno'] == hrac1].iloc[0]
    h2 = df_final[df_final['Jméno'] == hrac2].iloc[0]
    
    def format_diff(val, is_lower_better=False, is_percent=False, is_rank=False):
        if is_rank:
            if val < 0:
                return f'<span style="color:#28a745;font-weight:bold;">▲ {abs(val)}</span>'
            elif val > 0:
                return f'<span style="color:#dc3545;font-weight:bold;">▼ {abs(val)}</span>'
            return '<span style="color:#6c757d;">=</span>'
            
        if abs(val) < 1e-5:
            return '<span style="color:#6c757d;">=</span>'
            
        sign = "+" if val > 0 else ""
        color = "#28a745" if (val > 0 if not is_lower_better else val < 0) else "#dc3545"
        suffix = "%" if is_percent else ""
        return f'<span style="color:{color};font-weight:bold;">{sign}{round(val, 2)}{suffix}</span>'

    l1, l2 = h1['Liga'], h2['Liga']
    r1, r2 = int(h1['Liga_Rank']), int(h2['Liga_Rank'])
    b1, b2 = round(h1['Liga Body'] / 10, 1), round(h2['Liga Body'] / 10, 1)
    b_stab1, b_stab2 = round(h1['Bonus_Stabilita'], 2), round(h2['Bonus_Stabilita'], 2)
    odch1, odch2 = round(h1['Odchylka'], 2), round(h2['Odchylka'], 2)
    p1, p2 = round(h1['Průměr na hod'], 2), round(h2['Průměr na hod'], 2)
    t1, t2 = int(h1['Pocet_Turnaju']), int(h2['Pocet_Turnaju'])
    hod1, hod2 = int(h1['Celkem_Hodu']), int(h2['Celkem_Hodu'])
    f1_pct, f2_pct = h1['Forma_Pct'], h2['Forma_Pct']
    
    rec10_1 = int(h1.get('Max_Kolo_10', 0))
    rec10_2 = int(h2.get('Max_Kolo_10', 0))
    rec15_1 = int(h1.get('Max_Kolo_15', 0))
    rec15_2 = int(h2.get('Max_Kolo_15', 0))

    def render_record_row(title, r1_val, r2_val):
        if r1_val > 0 and r2_val > 0:
            w1 = 'class="winner-cell"' if r1_val > r2_val else ""
            w2 = 'class="winner-cell"' if r2_val > r1_val else ""
            diff_str = f"{format_diff(r1_val - r2_val)} b."
            c1_str = f"{r1_val} b. / kolo"
            c2_str = f"{r2_val} b. / kolo"
        elif r1_val > 0:
            w1 = 'class="winner-cell"'
            w2 = ""
            c1_str = f"{r1_val} b. / kolo"
            c2_str = '<span style="color:#6c757d;">—</span>'
            diff_str = "—"
        elif r2_val > 0:
            w1 = ""
            w2 = 'class="winner-cell"'
            c1_str = '<span style="color:#6c757d;">—</span>'
            c2_str = f"{r2_val} b. / kolo"
            diff_str = "—"
        else:
            w1, w2 = "", ""
            c1_str = '<span style="color:#6c757d;">—</span>'
            c2_str = '<span style="color:#6c757d;">—</span>'
            diff_str = "—"
            
        return f'<tr><td class="metric-name">{title}</td><td {w1}>{c1_str}</td><td {w2}>{c2_str}</td><td>{diff_str}</td></tr>'

    if filtr_hodu == "10 hodů / kolo":
        record_rows_html = render_record_row("🔥 Osobní rekord (10 hodů)", rec10_1, rec10_2)
    elif filtr_hodu == "15 hodů / kolo":
        record_rows_html = render_record_row("🔥 Osobní rekord (15 hodů)", rec15_1, rec15_2)
    else:
        record_rows_html = render_record_row("🔥 Osobní rekord (10 hodů)", rec10_1, rec10_2) + render_record_row("🔥 Osobní rekord (15 hodů)", rec15_1, rec15_2)
    
    html = f"""<style>
.comp-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 15px;
    margin-top: 10px;
    margin-bottom: 25px;
}}
.comp-table th {{
    background-color: #edf2f7;
    color: #2d3748;
    font-weight: bold;
    padding: 12px;
    border-bottom: 2px solid #cbd5e0;
    text-align: center;
}}
.comp-table td {{
    padding: 12px;
    border-bottom: 1px solid #e2e8f0;
    text-align: center;
    color: #1a202c;
}}
.comp-table tr:hover {{
    background-color: #f7fafc;
}}
.metric-name {{
    font-weight: 600;
    text-align: left !important;
    color: #2d3748;
    width: 30%;
}}
.winner-cell {{
    background-color: #e6fffa;
    font-weight: bold;
}}
</style>
<table class="comp-table">
<thead>
<tr>
<th style="text-align: left;">Statistika</th>
<th>👤 {hrac1}</th>
<th>👥 {hrac2}</th>
<th>Rozdíl (pro {hrac1})</th>
</tr>
</thead>
<tbody>
<tr>
<td class="metric-name">🏆 Zařazení (Liga)</td>
<td>{l1}</td>
<td>{l2}</td>
<td>-</td>
</tr>
<tr>
<td class="metric-name">🏅 Pořadí v lize</td>
<td class="{"winner-cell" if r1 < r2 else ""}">#{r1}</td>
<td class="{"winner-cell" if r2 < r1 else ""}">#{r2}</td>
<td>{format_diff(r1 - r2, is_rank=True)}</td>
</tr>
<tr>
<td class="metric-name">⭐ Ligové body</td>
<td class="{"winner-cell" if b1 > b2 else ""}">{b1} b.</td>
<td class="{"winner-cell" if b2 > b1 else ""}">{b2} b.</td>
<td>{format_diff(b1 - b2)} b.</td>
</tr>
<tr>
<td class="metric-name">⚖️ Bonus za stabilitu</td>
<td class="{"winner-cell" if b_stab1 > b_stab2 else ""}">{b_stab1:.2f} b. <span style="font-size: 12px; color: #6c757d;">(σ = {odch1:.1f})</span></td>
<td class="{"winner-cell" if b_stab2 > b_stab1 else ""}">{b_stab2:.2f} b. <span style="font-size: 12px; color: #6c757d;">(σ = {odch2:.1f})</span></td>
<td>{format_diff(b_stab1 - b_stab2)} b.</td>
</tr>
<tr>
<td class="metric-name">🎯 Celkový Ø/hod</td>
<td class="{"winner-cell" if p1 > p2 else ""}">{p1}</td>
<td class="{"winner-cell" if p2 > p1 else ""}">{p2}</td>
<td>{format_diff(p1 - p2)}</td>
</tr>
{record_rows_html}
<tr>
<td class="metric-name">📈 Aktuální forma</td>
<td>{round(f1_pct, 1)} %</td>
<td>{round(f2_pct, 1)} %</td>
<td>{format_diff(f1_pct - f2_pct)} %</td>
</tr>
<tr>
<td class="metric-name">🎳 Odehrané turnaje (hodů)</td>
<td>{t1} ({hod1} h.)</td>
<td>{t2} ({hod2} h.)</td>
<td>{format_diff(t1 - t2)} turnajů</td>
</tr>
</tbody>
</table>"""
    return html

def render_player_profile(df_final, df_raw):
    st.markdown("## 👤 Profil hráče a detailní statistiky")
    
    hraci_seznam = sorted(df_final['Jméno'].unique())
    col_sel1, col_sel2, col_sel3 = st.columns([2, 2, 1.5])
    with col_sel1:
        vybrany_hrac = st.selectbox("👤 Vyberte hlavního hráče:", hraci_seznam)
    with col_sel2:
        dalsi_hraci = [h for h in hraci_seznam if h != vybrany_hrac]
        porovnavany_hrac = st.selectbox("⚖️ Porovnat s hráčem (volitelné):", ["-- Vyberte hráče k porovnání --"] + dalsi_hraci)
        if porovnavany_hrac == "-- Vyberte hráče k porovnání --":
            porovnavany_hrac = None
    with col_sel3:
        filtr_hodu = st.selectbox("🎯 Filtr formátu turnaje:", ["Všechny formáty", "10 hodů / kolo", "15 hodů / kolo"])

    hrac_info = df_final[df_final['Jméno'] == vybrany_hrac].iloc[0]
    p_id = hrac_info.get('ID_Hrace')
    if p_id is not None and not pd.isna(p_id):
        hrac_raw = df_raw[df_raw['ID_Hrace'] == int(p_id)].sort_values('Datum_Sort').copy()
    else:
        hrac_raw = df_raw[df_raw['Jméno'] == vybrany_hrac].sort_values('Datum_Sort').copy()
    
    if filtr_hodu == "10 hodů / kolo":
        hrac_filtrovany = hrac_raw[hrac_raw['limit_hodu'] == 10].copy()
    elif filtr_hodu == "15 hodů / kolo":
        hrac_filtrovany = hrac_raw[hrac_raw['limit_hodu'] == 15].copy()
    else:
        hrac_filtrovany = hrac_raw.copy()
        
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    with m1:
        st.metric("🏆 Zařazení", hrac_info['Liga'], f"#{int(hrac_info['Liga_Rank'])} v lize")
    with m2:
        st.metric("⭐ Ligové body", f"{round(hrac_info['Liga Body'] / 10, 1)} b.")
    with m3:
        st.metric("🎯 Celkový Ø/hod", f"{round(hrac_info['Průměr na hod'], 2)}")
    with m4:
        posl_t = hrac_info.get('Posledni_Turnaj', '-')
        pred_t = hrac_info.get('Predchozi_Turnaj', '-')
        forma_help = f"Srovnání posledního odehraného turnaje ({posl_t}) s předchozím odehraným turnajem ({pred_t})" if hrac_info['Pocet_Turnaju'] >= 2 else "1. odehraný turnaj"
        if hrac_info['Forma_Pct'] >= 5.0:
            st.metric("📈 Aktuální forma", "Rostoucí", f"+{round(hrac_info['Forma_Pct'], 1)} %", help=forma_help)
        elif hrac_info['Forma_Pct'] <= -5.0:
            st.metric("📉 Aktuální forma", "Klesající", f"{round(hrac_info['Forma_Pct'], 1)} %", help=forma_help)
        else:
            delta_val = f"{round(hrac_info['Forma_Pct'], 1)} %" if hrac_info['Pocet_Turnaju'] >= 2 else "1. turnaj"
            st.metric("📊 Aktuální forma", "Stabilní", delta_val, delta_color="off", help=forma_help)
    with m5:
        max_10 = int(hrac_info.get('Max_Kolo_10', 0))
        max_15 = int(hrac_info.get('Max_Kolo_15', 0))
        if filtr_hodu == "10 hodů / kolo":
            rec_str = f"{max_10} b. / kolo" if max_10 > 0 else "—"
            st.metric("🔥 Osobní rekord (10h)", rec_str)
        elif filtr_hodu == "15 hodů / kolo":
            rec_str = f"{max_15} b. / kolo" if max_15 > 0 else "—"
            st.metric("🔥 Osobní rekord (15h)", rec_str)
        else:
            s_10 = f"{max_10} b." if max_10 > 0 else "—"
            s_15 = f"{max_15} b." if max_15 > 0 else "—"
            st.metric("🔥 Osobní rekord", f"{s_10} (10h)", f"15h: {s_15}", delta_color="off")
    with m6:
        st.metric("🎳 Turnaje", f"{int(hrac_info['Pocet_Turnaju'])} odehráno", f"{int(hrac_info['Celkem_Hodu'])} hodů")
        
    st.markdown("---")

    if hrac_filtrovany.empty:
        st.warning(f"Hráč **{vybrany_hrac}** nemá žádné odehrané turnaje ve formátu {filtr_hodu}.")
        return

    # Pokud porovnáváme, načteme a vyfiltrujeme i druhého hráče
    hrac2_filtrovany = pd.DataFrame()
    if porovnavany_hrac:
        h2_info = df_final[df_final['Jméno'] == porovnavany_hrac].iloc[0]
        p2_id = h2_info.get('ID_Hrace')
        if p2_id is not None and not pd.isna(p2_id):
            hrac2_raw = df_raw[df_raw['ID_Hrace'] == int(p2_id)].sort_values('Datum_Sort').copy()
        else:
            hrac2_raw = df_raw[df_raw['Jméno'] == porovnavany_hrac].sort_values('Datum_Sort').copy()
        if filtr_hodu == "10 hodů / kolo":
            hrac2_filtrovany = hrac2_raw[hrac2_raw['limit_hodu'] == 10].copy()
        elif filtr_hodu == "15 hodů / kolo":
            hrac2_filtrovany = hrac2_raw[hrac2_raw['limit_hodu'] == 15].copy()
        else:
            hrac2_filtrovany = hrac2_raw.copy()
            
        if hrac2_filtrovany.empty:
            st.warning(f"Srovnávaný hráč **{porovnavany_hrac}** nemá žádné odehrané turnaje ve formátu {filtr_hodu}.")

    # Zobrazení tabulky přímého srovnání
    if porovnavany_hrac:
        st.markdown(f"### ⚖️ Přímé srovnání: {vybrany_hrac} vs. {porovnavany_hrac}")
        comp_html = generate_comparison_table(vybrany_hrac, porovnavany_hrac, df_final, filtr_hodu=filtr_hodu)
        if hasattr(st, "html"):
            st.html(comp_html)
        else:
            st.markdown(comp_html, unsafe_allow_html=True)

    graf_data = []
    # Hlavní hráč
    for _, r in hrac_filtrovany.iterrows():
        hody_v_turnaji = len(r['Surove_Body']) * r['limit_hodu']
        avg_turnaj = r['Body'] / hody_v_turnaji if hody_v_turnaji > 0 else 0
        label = f"{r['Datum_Format']} ({r['limit_hodu']}h)"
        graf_data.append({
            "Hráč": vybrany_hrac,
            "Datum": r['Datum_Format'],
            "Datum_Sort": r['Datum_Sort'],
            "Label": label,
            "Limit": f"{r['limit_hodu']} hodů",
            "Body": r['Body'],
            "Průměr na hod": round(avg_turnaj, 2),
            "Umístění": f"{r['Umisteni']}. z {r['Pocet_Hracu']}",
            "Max kolo": max(r['Surove_Body']) if r['Surove_Body'] else 0
        })
        
    # Druhý hráč
    if porovnavany_hrac and not hrac2_filtrovany.empty:
        for _, r in hrac2_filtrovany.iterrows():
            hody_v_turnaji = len(r['Surove_Body']) * r['limit_hodu']
            avg_turnaj = r['Body'] / hody_v_turnaji if hody_v_turnaji > 0 else 0
            label = f"{r['Datum_Format']} ({r['limit_hodu']}h)"
            graf_data.append({
                "Hráč": porovnavany_hrac,
                "Datum": r['Datum_Format'],
                "Datum_Sort": r['Datum_Sort'],
                "Label": label,
                "Limit": f"{r['limit_hodu']} hodů",
                "Body": r['Body'],
                "Průměr na hod": round(avg_turnaj, 2),
                "Umístění": f"{r['Umisteni']}. z {r['Pocet_Hracu']}",
                "Max kolo": max(r['Surove_Body']) if r['Surove_Body'] else 0
            })
    
    df_graf = pd.DataFrame(graf_data)
    if not df_graf.empty:
        df_graf = df_graf.sort_values('Datum_Sort')
    
    if porovnavany_hrac and not hrac2_filtrovany.empty:
        st.markdown("### 📈 Srovnání vývoje průměru na hod")
        fig_prumer = px.line(
            df_graf, 
            x="Label", 
            y="Průměr na hod", 
            color="Hráč",
            color_discrete_map={
                vybrany_hrac: "#1f77b4",
                porovnavany_hrac: "#ff4b4b"
            },
            markers=True,
            hover_data={"Datum": True, "Průměr na hod": True, "Body": True, "Umístění": True, "Label": False, "Hráč": True},
            title=f"Srovnání vývoje formy"
        )
        fig_prumer.update_traces(line=dict(width=3), marker=dict(size=9))
        fig_prumer.add_hline(y=4.0, line_dash="dash", line_color="green", annotation_text="Hranice Master Ligy (4.0)", annotation_position="bottom right")
        fig_prumer.update_layout(xaxis_title="Turnaj", yaxis_title="Průměr na hod", hovermode="closest", height=400, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_prumer, use_container_width=True)

        st.markdown("### 🎯 Body v jednotlivých kolech")
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.markdown(f"##### {vybrany_hrac}")
            kola_data1 = []
            for _, r in hrac_filtrovany.iterrows():
                for k_idx, k_val in enumerate(r['Surove_Body']):
                    kola_data1.append({
                        "Turnaj": f"{r['Datum_Format']} ({r['limit_hodu']}h)",
                        "Kolo": f"{k_idx + 1}. kolo",
                        "Body": k_val
                    })
            df_kola1 = pd.DataFrame(kola_data1)
            fig_kola1 = px.bar(
                df_kola1, 
                x="Turnaj", 
                y="Body", 
                color="Kolo", 
                barmode="group",
                title=f"Náhozy – {vybrany_hrac}",
                color_discrete_sequence=px.colors.qualitative.Safe
            )
            fig_kola1.update_layout(xaxis_title="Turnaj", yaxis_title="Počet bodů v kole", height=380, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_kola1, use_container_width=True)
            
        with col_c2:
            st.markdown(f"##### {porovnavany_hrac}")
            kola_data2 = []
            for _, r in hrac2_filtrovany.iterrows():
                for k_idx, k_val in enumerate(r['Surove_Body']):
                    kola_data2.append({
                        "Turnaj": f"{r['Datum_Format']} ({r['limit_hodu']}h)",
                        "Kolo": f"{k_idx + 1}. kolo",
                        "Body": k_val
                    })
            df_kola2 = pd.DataFrame(kola_data2)
            fig_kola2 = px.bar(
                df_kola2, 
                x="Turnaj", 
                y="Body", 
                color="Kolo", 
                barmode="group",
                title=f"Náhozy – {porovnavany_hrac}",
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_kola2.update_layout(xaxis_title="Turnaj", yaxis_title="Počet bodů v kole", height=380, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_kola2, use_container_width=True)
            
    else:
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            st.markdown("### 📈 Vývoj průměru na hod")
            fig_prumer = px.line(
                df_graf, 
                x="Label", 
                y="Průměr na hod", 
                markers=True,
                hover_data={"Datum": True, "Průměr na hod": True, "Body": True, "Umístění": True, "Label": False},
                title=f"Vývoj formy – {vybrany_hrac}"
            )
            fig_prumer.update_traces(line=dict(color="#1f77b4", width=3), marker=dict(size=9, color="#ff7f0e"))
            fig_prumer.add_hline(y=4.0, line_dash="dash", line_color="green", annotation_text="Hranice Master Ligy (4.0)", annotation_position="bottom right")
            fig_prumer.update_layout(xaxis_title="Turnaj", yaxis_title="Průměr na hod", hovermode="closest", height=380, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_prumer, use_container_width=True)

        with col_g2:
            st.markdown("### 🎯 Body v jednotlivých kolech")
            kola_data = []
            for _, r in hrac_filtrovany.iterrows():
                for k_idx, k_val in enumerate(r['Surove_Body']):
                    kola_data.append({
                        "Turnaj": f"{r['Datum_Format']} ({r['limit_hodu']}h)",
                        "Kolo": f"{k_idx + 1}. kolo",
                        "Body": k_val
                    })
            df_kola = pd.DataFrame(kola_data)
            
            fig_kola = px.bar(
                df_kola, 
                x="Turnaj", 
                y="Body", 
                color="Kolo", 
                barmode="group",
                title=f"Výsledky náhozů – {vybrany_hrac}",
                color_discrete_sequence=px.colors.qualitative.Safe
            )
            fig_kola.update_layout(xaxis_title="Turnaj", yaxis_title="Počet bodů v kole", height=380, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_kola, use_container_width=True)

    # Příprava historie turnajů (tabulky)
    hrac_turnaje_rows = []
    max_kol_hrac = max((len(r['Surove_Body']) for _, r in hrac_filtrovany.iterrows()), default=4)
    
    for _, r in hrac_filtrovany.sort_values('Datum_Sort', ascending=False).iterrows():
        rounds = r['Surove_Body']
        hody_t = len(rounds) * r['limit_hodu']
        prum_t = r['Body'] / hody_t if hody_t > 0 else 0
        
        row_t = {
            "Datum": r['Datum_Format'],
            "Formát": f"{r['limit_hodu']} hodů/kolo",
            "Umístění": f"{r['Umisteni']}. / {r['Pocet_Hracu']}"
        }
        for i in range(max_kol_hrac):
            row_t[f"{i+1}."] = rounds[i] if i < len(rounds) else "-"
        row_t["Celkem"] = r['Body']
        row_t["Liga Body"] = round(r['Ligove_Body'] / 10, 1)
        row_t["Ø/hod"] = round(prum_t, 2)
        row_t["Max"] = max(rounds) if rounds else 0
        hrac_turnaje_rows.append(row_t)
        
    df_hrac_turnaje = pd.DataFrame(hrac_turnaje_rows)
    if not df_hrac_turnaje.empty:
        df_hrac_turnaje.insert(0, "", range(1, len(df_hrac_turnaje) + 1))

    # Historie druhého hráče
    df_hrac2_turnaje = pd.DataFrame()
    if porovnavany_hrac and not hrac2_filtrovany.empty:
        hrac2_turnaje_rows = []
        max_kol_hrac2 = max((len(r['Surove_Body']) for _, r in hrac2_filtrovany.iterrows()), default=4)
        
        for _, r in hrac2_filtrovany.sort_values('Datum_Sort', ascending=False).iterrows():
            rounds = r['Surove_Body']
            hody_t = len(rounds) * r['limit_hodu']
            prum_t = r['Body'] / hody_t if hody_t > 0 else 0
            
            row_t = {
                "Datum": r['Datum_Format'],
                "Formát": f"{r['limit_hodu']} hodů/kolo",
                "Umístění": f"{r['Umisteni']}. / {r['Pocet_Hracu']}"
            }
            for i in range(max_kol_hrac2):
                row_t[f"{i+1}."] = rounds[i] if i < len(rounds) else "-"
            row_t["Celkem"] = r['Body']
            row_t["Liga Body"] = round(r['Ligove_Body'] / 10, 1)
            row_t["Ø/hod"] = round(prum_t, 2)
            row_t["Max"] = max(rounds) if rounds else 0
            hrac2_turnaje_rows.append(row_t)
            
        df_hrac2_turnaje = pd.DataFrame(hrac2_turnaje_rows)
        if not df_hrac2_turnaje.empty:
            df_hrac2_turnaje.insert(0, "", range(1, len(df_hrac2_turnaje) + 1))

    if porovnavany_hrac and not df_hrac2_turnaje.empty:
        st.markdown(f"### 👤 Historie turnajů – {vybrany_hrac}")
        if not df_hrac_turnaje.empty:
            display_tournament_table(df_hrac_turnaje)
        else:
            st.info(f"Hráč {vybrany_hrac} nemá v tomto formátu žádné odehrané turnaje.")
            
        st.markdown(f"### 👥 Historie turnajů – {porovnavany_hrac}")
        display_tournament_table(df_hrac2_turnaje)
    else:
        st.markdown("### 📜 Historie turnajů hráče")
        if not df_hrac_turnaje.empty:
            display_tournament_table(df_hrac_turnaje)
        else:
            st.info("Žádná historie.")

def render_vyrovnanost_a_skokani(df_raw, df_raw_sezona):
    st.markdown("## ⚖️ Vyrovnanost hodů & 🚀 Skokani ligy")
    st.caption("Stabilita a bonus za vyrovnanost se počítají z turnajů aktuálního ročníku; skokani a progres z celé historie.")
    
    # --- VÝPOČET VYROVNANOSTI HRÁČŮ ---
    vyrovnanost_rows = []
    for hrac_jmeno, group in df_raw_sezona.groupby('Jméno'):
        vsechna_kola = [h for sublist in group['Surove_Body'] for h in sublist]
        pocet_kol = len(vsechna_kola)
        pocet_t = len(group)
        celkem_h = sum(len(row['Surove_Body']) * row['limit_hodu'] for _, row in group.iterrows())
        prumer_hod = group['Body'].sum() / celkem_h if celkem_h > 0 else 0
        # Průměrná normalizovaná odchylka a průměr turnajových bonusů (shodné s tab1 / profilem)
        odchylka = group['Sigma_Turnaj'].mean() if pocet_t > 0 else 0
        min_kolo = min(vsechna_kola) if vsechna_kola else 0
        max_kolo = max(vsechna_kola) if vsechna_kola else 0
        bonus_st = group['Bonus_Turnaj'].mean() if pocet_t > 0 else 0
        liga_kat = "🏆 Master" if prumer_hod > 4.0 else "🥈 Challenge"

        vyrovnanost_rows.append({
            "Hráč": hrac_jmeno,
            "Liga": liga_kat,
            "Průměr na hod": round(prumer_hod, 2),
            "Odchylka": round(odchylka, 2),
            "Odchylka_str": f"±{round(odchylka, 2)} (15h ekv.)",
            "Rozpětí kol": f"{min_kolo} – {max_kolo} b.",
            "Rozdíl min/max": max_kolo - min_kolo,
            "Bonus stabilita": round(bonus_st, 2),
            "Bonus_str": f"+{round(bonus_st, 2)} b.",
            "Počet turnajů": pocet_t,
            "Počet kol": pocet_kol,
            "Aktivita": f"{pocet_t} turn. ({pocet_kol} kol)"
        })
        
    df_vyrovnanost = pd.DataFrame(vyrovnanost_rows)
    
    # --- VÝPOČET SKOKANŮ LIGY ---
    skoky_turnaje = []
    celkovy_progres_rows = []
    
    for p_id, group in df_raw.groupby('ID_Hrace'):
        hrac_jmeno = group.iloc[-1]['Jméno']
        s = group.sort_values('Datum_Sort').reset_index(drop=True)
        if len(s) >= 2:
            for i in range(len(s) - 1):
                t_curr = s.iloc[i]
                t_next = s.iloc[i+1]
                h_c = len(t_curr['Surove_Body']) * t_curr['limit_hodu']
                h_n = len(t_next['Surove_Body']) * t_next['limit_hodu']
                avg_c = t_curr['Body'] / h_c if h_c > 0 else 0
                avg_n = t_next['Body'] / h_n if h_n > 0 else 0
                diff = avg_n - avg_c
                pct = (diff / avg_c * 100) if avg_c > 0 else 0
                if diff > 0:
                    skoky_turnaje.append({
                        "Hráč": hrac_jmeno,
                        "Skok": diff,
                        "Skok_Pct": pct,
                        "Skok_str": f'<span style="color:#28a745;font-weight:bold;">+{round(diff, 2)} Ø/hod</span>',
                        "Narust_str": f'<span style="color:#28a745;font-weight:bold;">+{round(pct, 1)} %</span>',
                        "Vyvoj_str": f"{round(avg_c, 2)} ➔ <b>{round(avg_n, 2)}</b>",
                        "Z turnaje": t_curr['Datum_Format'],
                        "Do turnaje": t_next['Datum_Format'],
                        "Bonus": round(max(0, pct / 10), 2),
                        "Bonus_str": f"+{round(max(0, pct / 10), 2)} b."
                    })
            t_first = s.iloc[0]
            t_last = s.iloc[-1]
            h_f = len(t_first['Surove_Body']) * t_first['limit_hodu']
            h_l = len(t_last['Surove_Body']) * t_last['limit_hodu']
            avg_f = t_first['Body'] / h_f if h_f > 0 else 0
            avg_l = t_last['Body'] / h_l if h_l > 0 else 0
            diff_tot = avg_l - avg_f
            pct_tot = (diff_tot / avg_f * 100) if avg_f > 0 else 0
            trend_badge = '<span style="color:#28a745;font-weight:bold;">▲ Roste</span>' if diff_tot > 0.1 else ('<span style="color:#dc3545;font-weight:bold;">▼ Klesá</span>' if diff_tot < -0.1 else '<span style="color:#6c757d;font-weight:bold;">▬ Stabilní</span>')
            posun_color = "#28a745" if diff_tot > 0 else ("#dc3545" if diff_tot < 0 else "#6c757d")
            posun_sign = "+" if diff_tot > 0 else ""
            celkovy_progres_rows.append({
                "Hráč": hrac_jmeno,
                "První Ø": round(avg_f, 2),
                "Aktuální Ø": round(avg_l, 2),
                "Posun": diff_tot,
                "Posun_str": f'<span style="color:{posun_color};font-weight:bold;">{posun_sign}{round(diff_tot, 2)} Ø/hod</span>',
                "Posun_Pct": pct_tot,
                "Narust_str": f'<span style="color:{posun_color};font-weight:bold;">{posun_sign}{round(pct_tot, 1)} %</span>',
                "Trend": trend_badge,
                "Turnaje": len(s)
            })

    df_skoky = pd.DataFrame(skoky_turnaje)
    df_progres = pd.DataFrame(celkovy_progres_rows)
    # Přehledové metriky (Karty)
    col_st1, col_st2, col_st3, col_st4 = st.columns(4)
    if not df_vyrovnanost.empty:
        nej_stab_hrac = df_vyrovnanost.sort_values(by=['Odchylka', 'Průměr na hod'], ascending=[True, False]).iloc[0]
        with col_st1:
            st.metric("🎯 Král vyrovnanosti", nej_stab_hrac["Hráč"], f"σ = ±{nej_stab_hrac['Odchylka']} (15h ekv.) ({nej_stab_hrac['Liga']})")
        avg_odchylka = df_vyrovnanost['Odchylka'].mean()
        with col_st2:
            st.metric("⚖️ Průměrná stabilita ligy", f"±{round(avg_odchylka, 2)} (15h ekv.)", f"{len(df_vyrovnanost)} hráčů")
    if not df_skoky.empty:
        nej_skok_zaznam = df_skoky.sort_values(by=['Skok_Pct', 'Skok'], ascending=[False, False]).iloc[0]
        with col_st3:
            st.metric("🚀 Rekordní skokan ligy", nej_skok_zaznam["Hráč"], f"+{round(nej_skok_zaznam['Skok_Pct'], 1)} % (+{round(nej_skok_zaznam['Skok'], 2)} Ø/hod)")
    else:
        with col_st3:
            st.metric("🚀 Rekordní skokan ligy", "—", "Zatím 1 turnaj")
    if not df_progres.empty:
        nej_progres_zaznam = df_progres.sort_values(by=['Posun_Pct', 'Posun'], ascending=[False, False]).iloc[0]
        with col_st4:
            st.metric("📈 Největší ligový růst", nej_progres_zaznam["Hráč"], f"+{round(nej_progres_zaznam['Posun_Pct'], 1)} % (+{round(nej_progres_zaznam['Posun'], 2)} Ø/hod)")
    else:
        with col_st4:
            st.metric("📈 Největší ligový růst", "—", "Zatím 1 turnaj")

    st.markdown("---")
    sub_tab1, sub_tab2 = st.tabs(["⚖️ Tabulka vyrovnanosti ligy", "🚀 Skokani ligy & Progres"])
    
    with sub_tab1:
        st.info("💡 **Směrodatná odchylka (σ):** Měří stabilitu náhozů mezi koly v jednotlivých turnajích aktuálního ročníku (přepočteno na 15hodový ekvivalent, aby 10h a 15h formáty měly stejnou váhu). Čím je hodnota nižší, tím menší výkyvy hráč má a tím spolehlivější výkon podává. Za vyrovnanost každého turnaje získává bonus, který se do ligové tabulky započítává jako průměr turnajových bonusů.")
        
        c_f1, c_f2 = st.columns([1, 1])
        with c_f1:
            filtr_liga = st.selectbox(
                "🔍 Filtrovat hráče:",
                options=["Všichni hráči", "🏆 Pouze Master Liga", "🥈 Pouze Challenge Liga", "👥 Pouze hráči s ≥ 2 turnaji"],
                key="filtr_vyrovnanost"
            )
        with c_f2:
            razeni_vyr = st.selectbox(
                "↕️ Řadit podle:",
                options=["Nejvyrovnanější (nejmenší odchylka σ)", "Dle průměru na hod (Ø/hod)", "Dle bonusu za stabilitu", "Dle nejmenšího rozpětí kol"],
                key="razeni_vyrovnanost"
            )
            
        df_vyr_filtered = df_vyrovnanost.copy()
        if filtr_liga == "🏆 Pouze Master Liga":
            df_vyr_filtered = df_vyr_filtered[df_vyr_filtered["Liga"] == "🏆 Master"]
        elif filtr_liga == "🥈 Pouze Challenge Liga":
            df_vyr_filtered = df_vyr_filtered[df_vyr_filtered["Liga"] == "🥈 Challenge"]
        elif filtr_liga == "👥 Pouze hráči s ≥ 2 turnaji":
            df_vyr_filtered = df_vyr_filtered[df_vyr_filtered["Počet turnajů"] >= 2]
            
        if razeni_vyr == "Nejvyrovnanější (nejmenší odchylka σ)":
            df_vyr_filtered = df_vyr_filtered.sort_values(by=["Odchylka", "Průměr na hod"], ascending=[True, False])
        elif razeni_vyr == "Dle průměru na hod (Ø/hod)":
            df_vyr_filtered = df_vyr_filtered.sort_values(by=["Průměr na hod", "Odchylka"], ascending=[False, True])
        elif razeni_vyr == "Dle bonusu za stabilitu":
            df_vyr_filtered = df_vyr_filtered.sort_values(by=["Bonus stabilita", "Odchylka"], ascending=[False, True])
        elif razeni_vyr == "Dle nejmenšího rozpětí kol":
            df_vyr_filtered = df_vyr_filtered.sort_values(by=["Rozdíl min/max", "Odchylka"], ascending=[True, True])
            
        df_vyr_filtered = df_vyr_filtered.reset_index(drop=True)
        df_vyr_filtered.insert(0, "", range(1, len(df_vyr_filtered) + 1))
        
        cols_show_vyr = ["", "Hráč", "Liga", "Průměr na hod", "Odchylka_str", "Rozpětí kol", "Bonus_str", "Aktivita"]
        df_vyr_display = df_vyr_filtered[cols_show_vyr].rename(columns={
            "Průměr na hod": "Ø/hod",
            "Odchylka_str": "Odchylka (σ)",
            "Bonus_str": "Bonus stabilita",
            "Aktivita": "Účast"
        })
        display_custom_styled_table(df_vyr_display, max_rows=12, left_cols=(2, 3))
        
    with sub_tab2:
        st.info("💡 **Skokan turnaje a ligy:** Oceňujeme růst formy a procentuální zlepšování hráčů. Hodnocení podle procent dává férovou šanci i méně zkušeným hráčům, kteří na sobě zapracovali a dosáhli největšího skoku.")
        
        col_sk1, col_sk2 = st.columns(2)
        with col_sk1:
            st.markdown("### 🔥 Největší meziturnajové skoky")
            st.caption("Historicky největší procentuální zlepšení průměru na hod mezi dvěma turnaji.")
            if not df_skoky.empty:
                df_skoky_sorted = df_skoky.sort_values(by=["Skok_Pct", "Skok"], ascending=[False, False]).reset_index(drop=True)
                df_skoky_sorted.insert(0, "", range(1, len(df_skoky_sorted) + 1))
                cols_skoky = ["", "Hráč", "Narust_str", "Skok_str", "Vyvoj_str", "Z turnaje", "Do turnaje", "Bonus_str"]
                df_skoky_display = df_skoky_sorted[cols_skoky].rename(columns={
                    "Narust_str": "Zlepšení %", "Skok_str": "Posun (Ø/hod)", "Vyvoj_str": "Vývoj Ø/hod", "Bonus_str": "Bonus"
                })
                display_custom_styled_table(df_skoky_display, max_rows=10, left_cols=(2, 6, 7))
            else:
                st.info("Zatím není dostatek odehraných turnajů pro zobrazení meziturnajových skoků.")
        with col_sk2:
            st.markdown("### 📈 Celkový ligový progres")
            st.caption("Celkový procentuální růst hráčů od jejich 1. odehraného turnaje po současnost.")
            if not df_progres.empty:
                df_progres_sorted = df_progres.sort_values(by=["Posun_Pct", "Posun"], ascending=[False, False]).reset_index(drop=True)
                df_progres_sorted.insert(0, "", range(1, len(df_progres_sorted) + 1))
                cols_progres = ["", "Hráč", "Narust_str", "Posun_str", "První Ø", "Aktuální Ø", "Trend", "Turnaje"]
                df_progres_display = df_progres_sorted[cols_progres].rename(columns={
                    "Narust_str": "Změna %", "Posun_str": "Celkový posun", "První Ø": "1. turnaj Ø", "Aktuální Ø": "Aktuální Ø", "Turnaje": "Turnajů"
                })
                display_custom_styled_table(df_progres_display, max_rows=10, left_cols=(2, 7))
            else:
                st.info("Zatím není dostatek odehraných turnajů pro zobrazení celkového progresu.")

def get_top3_liga_data(df_raw):
    rows = []
    for p_id, group in df_raw.groupby('ID_Hrace'):
        p_name = group.iloc[-1]['Jméno']
        tourneys = []
        for _, r in group.iterrows():
            pts = round(r['Ligove_Body'] / 10, 1)
            tourneys.append({
                'pts': pts,
                'datum': r['Datum_Format'],
                'limit': r['limit_hodu']
            })
        
        # Seřadíme turnaje hráče sestupně podle ligových bodů
        tourneys.sort(key=lambda x: x['pts'], reverse=True)
        top3 = tourneys[:3]
        total_pts = round(sum(t['pts'] for t in top3), 1)
        
        celkem_hodu = sum(len(row['Surove_Body']) * row['limit_hodu'] for _, row in group.iterrows())
        prum_hod = group['Body'].sum() / celkem_hodu if celkem_hodu > 0 else 0
        
        liga_kat = "🏆 Master" if prum_hod > 4.0 else "🥈 Challenge"
        
        t1_val = f"{top3[0]['pts']:.1f} b." if len(top3) > 0 else "—"
        t2_val = f"{top3[1]['pts']:.1f} b." if len(top3) > 1 else '<span style="color:#6c757d;">—</span>'
        t3_val = f"{top3[2]['pts']:.1f} b." if len(top3) > 2 else '<span style="color:#6c757d;">—</span>'
        
        rows.append({
            'ID_Hrace': p_id,
            'Hráč': p_name,
            'Kategorie': liga_kat,
            'Odehráno turnajů': len(group),
            'Započteno turnajů': len(top3),
            '1. nejlepší': t1_val,
            '2. nejlepší': t2_val,
            '3. nejlepší': t3_val,
            'Top 3 Body': total_pts,
            'Top 3 Body_str': f'<span style="color:#1b5e20;font-weight:bold;font-size:15px;">{total_pts:.1f} b.</span>',
            'Průměr na hod': round(prum_hod, 2),
            'Průměr_str': f"{round(prum_hod, 2):.2f}"
        })
        
    df_top3 = pd.DataFrame(rows)
    if not df_top3.empty:
        df_top3 = df_top3.sort_values(by=['Top 3 Body', 'Průměr na hod', 'Odehráno turnajů'], ascending=[False, False, False]).reset_index(drop=True)
        df_top3.insert(0, 'Pořadí', range(1, len(df_top3) + 1))
    return df_top3

def render_top3_liga(df_raw, df_final):
    st.markdown("## 🏅 Top 3 Liga")
    st.caption("Férový celosezónní žebříček oceňující pravidelnou účast a nejlepší výkony hráčů.")
    
    st.info("💡 **Princip hodnocení Top 3 Ligy:** Do celkového pořadí se každému hráči započítává součet **3 nejvyšších bodových zisků** (ligových bodů) ze všech odehraných turnajů. Hráčům s 1 nebo 2 účastmi se započítává prostý součet všech turnajů, které odehráli (bez umělých penalizací). Tento systém efektivně motivuje pravidelné návštěvníky a chrání čelo tabulky před zkreslením náhodnými jednorázovými návštěvníky.")
    
    df_top3 = get_top3_liga_data(df_raw)
    if df_top3.empty:
        st.info("Zatím nejsou k dispozici žádná data.")
        return
        
    # Medailisté
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    with col_m1:
        if len(df_top3) >= 1:
            h1 = df_top3.iloc[0]
            st.metric("🥇 1. Místo Top 3 Ligy", h1["Hráč"], f"{h1['Top 3 Body']:.1f} b. ({h1['Započteno turnajů']} započt.)")
    with col_m2:
        if len(df_top3) >= 2:
            h2 = df_top3.iloc[1]
            st.metric("🥈 2. Místo", h2["Hráč"], f"{h2['Top 3 Body']:.1f} b. ({h2['Započteno turnajů']} započt.)")
    with col_m3:
        if len(df_top3) >= 3:
            h3 = df_top3.iloc[2]
            st.metric("🥉 3. Místo", h3["Hráč"], f"{h3['Top 3 Body']:.1f} b. ({h3['Započteno turnajů']} započt.)")
    with col_m4:
        hraci_3plus = len(df_top3[df_top3['Započteno turnajů'] == 3])
        st.metric("🎳 Plný počet (3 turn.)", f"{hraci_3plus} hráčů", f"z {len(df_top3)} celkem")
        
    st.markdown("---")
    
    c_flt1, c_flt2 = st.columns([1, 1])
    with c_flt1:
        f_kat = st.selectbox("🎯 Filtrovat kategorii:", ["Všichni hráči", "🏆 Pouze Master Liga", "🥈 Pouze Challenge Liga"], key="top3_filter_kat")
    with c_flt2:
        hledat_hrace = st.text_input("🔍 Hledat hráče:", placeholder="Napište jméno...", key="top3_search_name")
        
    df_show = df_top3.copy()
    if f_kat == "🏆 Pouze Master Liga":
        df_show = df_show[df_show['Kategorie'] == "🏆 Master"].copy()
    elif f_kat == "🥈 Pouze Challenge Liga":
        df_show = df_show[df_show['Kategorie'] == "🥈 Challenge"].copy()
        
    if hledat_hrace:
        df_show = df_show[df_show['Hráč'].str.contains(hledat_hrace, case=False, na=False)].copy()
        
    if not df_show.empty:
        df_show['Pořadí'] = range(1, len(df_show) + 1)
        
        cols_display = [
            'Pořadí', 'Hráč', 'Kategorie', 'Odehráno turnajů', 'Započteno turnajů',
            '1. nejlepší', '2. nejlepší', '3. nejlepší', 'Top 3 Body_str', 'Průměr_str'
        ]
        df_table = df_show[cols_display].rename(columns={
            'Top 3 Body_str': 'Top 3 Body celkem',
            'Průměr_str': 'Ø/hod'
        })
        display_custom_styled_table(df_table, max_rows=15, left_cols=(2, 3))
    else:
        st.info("Podmínkám filtru neodpovídá žádný hráč.")


# --- HLAVNÍ LOGIKA ---
name_to_id, id_to_name = load_hraci_mapping()

all_stats = []
if os.path.exists(DATA_FOLDER):
    for file_name in [f for f in os.listdir(DATA_FOLDER) if f.endswith('.json')]:
        with open(os.path.join(DATA_FOLDER, file_name), 'r', encoding='utf-8') as f:
            data = json.load(f)
            limit_hodu = data.get("limit_hodu", 15)
            # Načtení dat
            turnaj_hraci = [{"Jméno": n.strip(), "Body": sum(s), "Surove_Body": s} for team in data.get('teams', {}).values() for n, s in team.items()]
            turnaj_hraci.sort(key=lambda x: x['Body'], reverse=True)
            match = re.search(r'(\d{4})-(\d{2})-(\d{2})', file_name)
            if match:
                year, month, day = match.groups()
                datum_format = f"{day}. {month}. {year}"
                datum_sort = f"{year}-{month}-{day}"
            else:
                datum_format = file_name.replace('.json', '')
                datum_sort = file_name
                
            player_ids = data.get("player_ids", {})
            for idx, hrac in enumerate(turnaj_hraci):
                p_name_orig = hrac["Jméno"]
                p_id = player_ids.get(p_name_orig)
                if p_id is None:
                    p_id = name_to_id.get(p_name_orig.lower())
                if p_id is None:
                    # Fallback na prefix/částečnou shodu (např. "Karel" -> "Karel W.")
                    for csv_name, csv_id in name_to_id.items():
                        if csv_name.startswith(p_name_orig.lower()) or p_name_orig.lower().startswith(csv_name):
                            p_id = csv_id
                            break
                if p_id is None:
                    p_id = hash(p_name_orig) % 100000
                
                p_id = int(p_id)
                p_name_current = id_to_name.get(p_id, p_name_orig)

                # Nový férový vzorec: místo hrubého součtu se použije Ø/hod + bonus za vyrovnanost tohoto turnaje
                p_hodu = len(hrac['Surove_Body']) * limit_hodu
                prumer_hod_t = hrac['Body'] / p_hodu if p_hodu > 0 else 0
                # sigma se přepočítává na 15hodový ekvivalent, aby 10h a 15h turnaje měly stejnou váhu
                sigma_turnaj = float(np.std([k / limit_hodu * 15 for k in hrac['Surove_Body']]))
                bonus_turnaj = max(0.0, (50.0 - sigma_turnaj) / 20.0)
                ligove_body = 60.0 * (
                    math.sqrt(len(turnaj_hraci)) * prumer_hod_t
                    / (math.log(idx + 1 + 3, 2) / 2.0)
                    + bonus_turnaj
                )

                all_stats.append({
                    **hrac, 
                    "Jméno": p_name_current,
                    "ID_Hrace": p_id,
                    "Ligove_Body": ligove_body,
                    "Sigma_Turnaj": sigma_turnaj,
                    "Bonus_Turnaj": bonus_turnaj, 
                    "Turnaj": file_name, 
                    "Datum_Sort": datum_sort, 
                    "Datum_Format": datum_format,
                    "limit_hodu": limit_hodu,
                    "Umisteni": idx + 1,
                    "Pocet_Hracu": len(turnaj_hraci)
                })

if all_stats:
    df_raw = pd.DataFrame(all_stats)

    # Aktuální ročník odvozený z data posledního odehraného turnaje
    SEZONA = df_raw["Datum_Sort"].max()[:4]
    df_raw_sezona = df_raw[df_raw["Datum_Sort"].str.startswith(SEZONA)].copy()
    if df_raw_sezona.empty:
        df_raw_sezona = df_raw.copy()

    # Forma a poslední/předchozí odehraný turnaj z CELÉ historie (i přes hranici ročníku)
    def process_forma(group):
        p_id = group.name
        forma = '<span style="color:#6c757d;font-weight:bold;font-size:15px;">▬</span>'
        forma_pct = 0.0
        posl_turnaj = "-"
        pred_turnaj = "-"
        if len(group) >= 2:
            s = group.sort_values('Datum_Sort')
            last_row = s.iloc[-1]
            prev_row = s.iloc[-2]
            posl_turnaj = last_row['Datum_Format']
            pred_turnaj = prev_row['Datum_Format']
            last_hody = len(last_row['Surove_Body']) * last_row['limit_hodu']
            prev_hody = len(prev_row['Surove_Body']) * prev_row['limit_hodu']
            last_avg = last_row['Body'] / last_hody if last_hody > 0 else 0
            prev_avg = prev_row['Body'] / prev_hody if prev_hody > 0 else 0
            if prev_avg > 0:
                forma_pct = ((last_avg - prev_avg) / prev_avg) * 100
                if forma_pct >= 5.0:
                    forma = '<span style="color:#28a745;font-weight:bold;font-size:16px;">▲</span>'
                elif forma_pct <= -5.0:
                    forma = '<span style="color:#dc3545;font-weight:bold;font-size:16px;">▼</span>'
                else:
                    forma = '<span style="color:#6c757d;font-weight:bold;font-size:15px;">▬</span>'
            else:
                forma = '<span style="color:#28a745;font-weight:bold;font-size:16px;">▲</span>' if last_avg > 0 else '<span style="color:#6c757d;font-weight:bold;font-size:15px;">▬</span>'
        elif len(group) == 1:
            posl_turnaj = group.iloc[0]['Datum_Format']
        return pd.Series({
            "Forma": forma,
            "Forma_Pct": forma_pct,
            "Posledni_Turnaj": posl_turnaj,
            "Predchozi_Turnaj": pred_turnaj
        })

    df_forma = df_raw.groupby('ID_Hrace').apply(process_forma, include_groups=False).reset_index()

    # Osobní maxima kol z CELÉ historie (profil hráče a porovnání)
    def process_max_kola(group):
        vse = [h for sublist in group['Surove_Body'] for h in sublist]
        vse_10 = [h for _, row in group[group['limit_hodu'] == 10].iterrows() for h in row['Surove_Body']]
        vse_15 = [h for _, row in group[group['limit_hodu'] == 15].iterrows() for h in row['Surove_Body']]
        return pd.Series({
            "Max_Kolo": max(vse) if vse else 0,
            "Max_Kolo_10": max(vse_10) if vse_10 else 0,
            "Max_Kolo_15": max(vse_15) if vse_15 else 0
        })

    df_max_kola = df_raw.groupby('ID_Hrace').apply(process_max_kola, include_groups=False).reset_index()

    def process_player(group):
        p_name = group.iloc[-1]['Jméno']
        p_id = group.name
        celkem_hodů = sum(len(row['Surove_Body']) * row['limit_hodu'] for _, row in group.iterrows())
        # Průměr turnajových bonusů a odchylek za turnaje sezóny
        bonus_stabilita = group['Bonus_Turnaj'].mean() if len(group) > 0 else 0.0
        odchylka = group['Sigma_Turnaj'].mean() if len(group) > 0 else 0.0
        prumerne_liga_body = group['Ligove_Body'].mean()
        prumer_na_hod = group['Body'].sum() / celkem_hodů if celkem_hodů > 0 else 0

        return pd.Series({
            "Jméno": p_name,
            "ID_Hrace": p_id,
            "Liga Body": prumerne_liga_body,
            "Průměr na hod": prumer_na_hod,
            "Pocet_Turnaju": len(group),
            "Celkem_Hodu": celkem_hodů,
            "Celkem_Bodu": group['Body'].sum(),
            "Odchylka": odchylka,
            "Bonus_Stabilita": bonus_stabilita
        })

    df_final = df_raw_sezona.groupby('ID_Hrace').apply(process_player, include_groups=False).reset_index(drop=True)
    # Forma, poslední a předchozí odehraný turnaj z celé historie (přes hranici ročníku)
    df_final = df_final.merge(
        df_forma[['ID_Hrace', 'Forma', 'Forma_Pct', 'Posledni_Turnaj', 'Predchozi_Turnaj']],
        on='ID_Hrace', how='left'
    )
    # Osobní rekordy kol z celé historie
    df_final = df_final.merge(
        df_max_kola[['ID_Hrace', 'Max_Kolo', 'Max_Kolo_10', 'Max_Kolo_15']],
        on='ID_Hrace', how='left'
    )
    df_final['Forma'] = df_final['Forma'].fillna('<span style="color:#6c757d;font-weight:bold;font-size:15px;">▬</span>')
    df_final['Forma_Pct'] = df_final['Forma_Pct'].fillna(0.0)
    df_final['Posledni_Turnaj'] = df_final['Posledni_Turnaj'].fillna('-')
    df_final['Predchozi_Turnaj'] = df_final['Predchozi_Turnaj'].fillna('-')
    # Skokan se přičítá JEDNOU po průměru ligových bodů (ne dělený počtem turnajů)
    df_final['Liga Body'] = df_final['Liga Body'] + df_final['Forma_Pct'].clip(lower=0) / 10.0
    df_final['Liga_Rank'] = df_final['Liga Body'].rank(method='min', ascending=False).astype(int)
    df_final['Liga'] = np.where(df_final['Průměr na hod'] > 4.0, "🏆 Master Liga", "🥈 Challenge Liga")

    # Vykreslení aplikace
    logo_path = os.path.join(DATA_FOLDER, "Studio_Galax_1920x1080.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(BASE_DIR, "Historie_turnaju_json", "Studio_Galax_1920x1080.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(os.path.dirname(BASE_DIR), "Historie_turnaju_json", "Studio_Galax_1920x1080.png")

    qr_path = os.path.join(DATA_FOLDER, "statistiky_qrcode.png")
    if not os.path.exists(qr_path):
        qr_path = os.path.join(BASE_DIR, "Historie_turnaju_json", "statistiky_qrcode.png")

    # Boční panel (Sidebar)
    with st.sidebar:
        if os.path.exists(logo_path):
            st.image(logo_path, use_container_width=True)
        st.markdown("### 🎳 Kuželky Liga")
        st.markdown("**Vibe Coder:** Jan Bugdol  \n**Studio:** Studio Galax  \n🤖 **Built with AI:** Claude & Gemini (Cline)")
        st.markdown("📧 [studiogalax.cz@gmail.com](mailto:studiogalax.cz@gmail.com?subject=Statistiky%20turnaje)")
        st.caption("Případné připomínky, nápady na funkce a vylepšení posílejte na e-mail.")
        
        if os.path.exists(qr_path):
            st.markdown("---")
            st.markdown("**📲 Sdílej statistiky:**")
            st.image(qr_path, width=180)
            st.markdown("🔗 [**bit.ly/3SGN1ay**](https://bit.ly/3SGN1ay)")

    st.title("📊 Statistiky kuželkářského turnaje")
    
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "📊 Ligová tabulka", 
        "🏅 Top 3 Liga", 
        "🎯 Průměr na hod", 
        "👤 Profil hráče", 
        "🏆 Top rekordy 10/15", 
        "📜 Historie turnajů", 
        "⚖️ Vyrovnanost & Skokani", 
        "📖 Pravidla a bodování"
    ])

    with tab1:
        PRUH_LIGY = 4.0
        c1, c2 = st.columns(2)
        with c1: 
            st.markdown("### 🏆 Master Liga")
            display_table(df_final[df_final['Průměr na hod'] > PRUH_LIGY], 'Liga Body', ['Jméno', 'Liga Body', 'Ø/hod', 'Forma'])
        with c2: 
            st.markdown("### 🥈 Challenge Liga")
            display_table(df_final[df_final['Průměr na hod'] <= PRUH_LIGY], 'Liga Body', ['Jméno', 'Liga Body', 'Ø/hod', 'Forma'])

    with tab2:
        render_top3_liga(df_raw_sezona, df_final)

    with tab3:
        c1, _ = st.columns(2)
        with c1:
            st.markdown("### 🎯 Pořadí dle průměru na hod")
            display_table(df_final, 'Průměr na hod', ['Jméno', 'Ø/hod', 'Liga Body', 'Forma'])

    with tab4:
        render_player_profile(df_final, df_raw)

    with tab5:
        # Rozdělíme záložku na dva sloupce
        c1, c2 = st.columns(2)
    
        with c1:
            st.markdown("### 🔥 Top 10 (10 hodů)")
            display_table(get_rekordy(10), 'Max', ['Jméno', 'Max', 'Datum'])
        
        with c2:
            st.markdown("### 🔥 Top 10 (15 hodů)")
            display_table(get_rekordy(15), 'Max', ['Jméno', 'Max', 'Datum'])

    with tab6:
        turnaje = get_all_tournaments()
        if not turnaje:
            st.info("Nebyly nalezeny žádné uložené turnaje.")
        else:
            vybrany_idx = st.selectbox(
                "📅 Vyberte turnaj:",
                options=range(len(turnaje)),
                format_func=lambda i: f"Turnaj ze dne {turnaje[i]['datum_format']} ({turnaje[i]['limit_hodu']} hodů na kolo, {turnaje[i]['pocet_hracu']} hráčů, {turnaje[i]['pocet_tymu']} týmů)"
            )
            
            turnaj = turnaje[vybrany_idx]
            t_data = turnaj["data"]
            limit_h = turnaj["limit_hodu"]
            teams_dict = t_data.get("teams", {})
            
            # Sestavení dat hráčů a vyhodnocení formy podle ID
            hraci_rows = []
            max_kol = max((len(r) for p in teams_dict.values() for r in p.values()), default=4)
            skokani = []
            stabilita_hraci = []
            t_player_ids = t_data.get("player_ids", {})
            
            for team_name, players in teams_dict.items():
                for player_name, rounds in players.items():
                    p_name_clean = player_name.strip()
                    p_id = t_player_ids.get(p_name_clean)
                    if p_id is None:
                        p_id = name_to_id.get(p_name_clean.lower())
                    if p_id is None:
                        for csv_name, csv_id in name_to_id.items():
                            if csv_name.startswith(p_name_clean.lower()) or p_name_clean.lower().startswith(csv_name):
                                p_id = csv_id
                                break
                    if p_id is not None:
                        p_id = int(p_id)
                        display_name = id_to_name.get(p_id, p_name_clean)
                    else:
                        display_name = p_name_clean

                    celkem = sum(rounds)
                    hody_celkem = len(rounds) * limit_h
                    prumer_hod = celkem / hody_celkem if hody_celkem > 0 else 0
                    max_kolo = max(rounds) if rounds else 0
                    
                    # Forma v porovnání s posledním odehraným turnajem hráče (vyhledání podle ID)
                    if p_id is not None:
                        prev_tourneys = df_raw[(df_raw['ID_Hrace'] == p_id) & (df_raw['Datum_Sort'] < turnaj['sort_key'])].sort_values('Datum_Sort')
                    else:
                        prev_tourneys = df_raw[(df_raw['Jméno'].str.lower() == display_name.lower()) & (df_raw['Datum_Sort'] < turnaj['sort_key'])].sort_values('Datum_Sort')
                    
                    forma_badge = '<span style="color:#6c757d;">—</span>'
                    if not prev_tourneys.empty and celkem > 0:
                        prev_row = prev_tourneys.iloc[-1]
                        prev_hody = len(prev_row['Surove_Body']) * prev_row['limit_hodu']
                        prev_avg = prev_row['Body'] / prev_hody if prev_hody > 0 else 0
                        
                        if prev_avg > 0:
                            diff_avg = prumer_hod - prev_avg
                            pct_diff = ((prumer_hod - prev_avg) / prev_avg) * 100
                            sign = "+" if diff_avg > 0 else ""
                            if pct_diff >= 5.0:
                                forma_badge = f'<span style="color:#28a745;font-weight:bold;">▲ {sign}{round(pct_diff, 1)} %</span>'
                            elif pct_diff <= -5.0:
                                forma_badge = f'<span style="color:#dc3545;font-weight:bold;">▼ {round(pct_diff, 1)} %</span>'
                            else:
                                forma_badge = f'<span style="color:#6c757d;font-weight:bold;">▬ {sign}{round(pct_diff, 1)} %</span>'
                            
                            if diff_avg > 0:
                                skokani.append({
                                    "Hráč": display_name,
                                    "diff_avg": diff_avg,
                                    "pct_diff": pct_diff
                                })
                    
                    row = {
                        "Hráč": display_name,
                        "Tým": team_name,
                    }
                    for i in range(max_kol):
                        row[f"{i+1}."] = rounds[i] if i < len(rounds) else "-"
                    row["Celkem"] = celkem
                    row["Liga Body"] = 0.0
                    row["Ø/hod"] = round(prumer_hod, 2)
                    row["Forma"] = forma_badge
                    row["Max"] = max_kolo
                    hraci_rows.append(row)
                    
                    if len(rounds) >= 2:
                        r_avgs = [r / limit_h for r in rounds]
                        stabilita_hraci.append({
                            "Hráč": display_name,
                            "std_hod": np.std(r_avgs),
                            "std_body": np.std(rounds)
                        })
                    
            df_turnaj_hraci = pd.DataFrame(hraci_rows)
            if not df_turnaj_hraci.empty:
                df_turnaj_hraci = df_turnaj_hraci.sort_values(by=["Celkem", "Max"], ascending=[False, False]).reset_index(drop=True)
                pocet_h = len(df_turnaj_hraci)
                df_turnaj_hraci["Liga Body"] = [
                    round(vypocitat_pokerove_body(r["Celkem"], idx + 1, pocet_h) / 10, 1)
                    for idx, r in df_turnaj_hraci.iterrows()
                ]
                df_turnaj_hraci.insert(0, "", range(1, len(df_turnaj_hraci) + 1))
                
            # Sestavení dat týmů
            tymy_rows = []
            for team_name, players in teams_dict.items():
                team_celkem = sum(sum(rounds) for rounds in players.values())
                p_cnt = len(players)
                team_avg = team_celkem / p_cnt if p_cnt > 0 else 0
                tymy_rows.append({
                    "Tým": team_name,
                    "Celkem": team_celkem,
                    "Počet hráčů": p_cnt,
                    "Ø na hráče": round(team_avg, 1)
                })
            df_turnaj_tymy = pd.DataFrame(tymy_rows)
            if not df_turnaj_tymy.empty:
                df_turnaj_tymy = df_turnaj_tymy.sort_values(by="Celkem", ascending=False).reset_index(drop=True)
                df_turnaj_tymy.insert(0, "", range(1, len(df_turnaj_tymy) + 1))
                
            # Rychlé shrnutí / metriky turnaje
            if not df_turnaj_hraci.empty and not df_turnaj_tymy.empty:
                # 1. Nejvyrovnanější výkon (nejmenší směrodatná odchylka průměru na hod mezi koly)
                if stabilita_hraci:
                    nej_stabilni = min(stabilita_hraci, key=lambda x: x["std_hod"])
                    stabilni_jmeno = nej_stabilni["Hráč"]
                    stabilni_popis = f"±{round(nej_stabilni['std_hod'], 2)} Ø/hod (±{round(nej_stabilni['std_body'], 1)} b.)"
                else:
                    stabilni_jmeno = "—"
                    stabilni_popis = "Nedostatek kol"

                # 2. Skokan turnaje (největší nárůst průměru na hod oproti předchozímu odehranému turnaji hráče)
                if skokani:
                    nej_skokan = max(skokani, key=lambda x: (x["pct_diff"], x["diff_avg"]))
                    skokan_jmeno = nej_skokan["Hráč"]
                    skokan_popis = f"+{round(nej_skokan['pct_diff'], 1)} % (+{round(nej_skokan['diff_avg'], 2)} Ø/hod)"
                else:
                    skokan_jmeno = "—"
                    skokan_popis = "1. turnaj / beze skoku"

                col_m1, col_m2, col_m3, col_m4, col_m5, col_m6 = st.columns(6)
                with col_m1:
                    st.metric("🥇 Vítěz jednotlivců", df_turnaj_hraci.iloc[0]["Hráč"], f"{df_turnaj_hraci.iloc[0]['Celkem']} b.")
                with col_m2:
                    st.metric("🏆 Vítězný tým", df_turnaj_tymy.iloc[0]["Tým"], f"{df_turnaj_tymy.iloc[0]['Celkem']} b.")
                with col_m3:
                    nej_kolo_idx = df_turnaj_hraci["Max"].idxmax()
                    nej_hrac = df_turnaj_hraci.loc[nej_kolo_idx]
                    st.metric("🔥 Nejlepší nához", f"{nej_hrac['Hráč']}", f"{nej_hrac['Max']} b.")
                with col_m4:
                    st.metric("🎯 Nejvyrovnanější hody", stabilni_jmeno, stabilni_popis)
                with col_m5:
                    st.metric("🚀 Skokan turnaje", skokan_jmeno, skokan_popis)
                with col_m6:
                    st.metric("📋 Formát turnaje", f"{limit_h} hodů / kolo", f"{len(df_turnaj_hraci)} hráčů / {len(df_turnaj_tymy)} týmů")
            
            st.markdown("---")
            
            # Zobrazení tabulek jednotlivců a týmů
            col_t1, col_t2 = st.columns([3, 2])
            with col_t1:
                st.markdown("### 👤 Pořadí jednotlivců")
                if not df_turnaj_hraci.empty:
                    display_tournament_table(df_turnaj_hraci)
            with col_t2:
                st.markdown("### 👥 Pořadí týmů")
                if not df_turnaj_tymy.empty:
                    display_tournament_table(df_turnaj_tymy)

        # Ročníková uzávěrka – jen čtení zamražených souborů (žádný přepočet)
        rocniky_dir = os.path.join(DATA_FOLDER, "rocniky")
        if os.path.exists(rocniky_dir):
            roc_files = sorted([f for f in os.listdir(rocniky_dir) if f.endswith(".json")])
            if roc_files:
                with st.expander("🏛️ Ročníková uzávěrka", expanded=False):
                    st.caption("Zamražené výsledky uzavřených ročníků – pouze ke čtení, bez přepočtu.")
                    vybrany_roc = st.selectbox(
                        "📅 Vyberte ročník:",
                        options=roc_files,
                        format_func=lambda f: f.replace(".json", ""),
                        key="vyber_rocnik"
                    )
                    try:
                        with open(os.path.join(rocniky_dir, vybrany_roc), 'r', encoding='utf-8') as f:
                            df_roc = pd.DataFrame(json.load(f))
                        st.dataframe(df_roc, hide_index=True, use_container_width=True)
                    except Exception as e:
                        st.warning(f"Soubor ročníku se nepodařilo načíst: {e}")

    with tab7:
        render_vyrovnanost_a_skokani(df_raw, df_raw_sezona)

    with tab8:
        st.markdown("## 📖 Pravidla ligy, bodování a výpočet statistik")
        st.caption("Kompletní přehled fungování ligy, férového hodnocení a vzorců pro všechny hráče.")
        
        c_p1, c_p2 = st.columns(2)
        
        with c_p1:
            st.markdown("### 🎯 1. Férovost formátů: Průměr na hod (Ø/hod)")
            st.markdown("""
            * Pokud je na turnaji méně hráčů, hraje se **15 hodů na kolo**.
            * Pokud je hráčů více, hraje se **10 hodů na kolo**.
            * **Aby byly výsledky 100% férové a srovnatelné**, veškeré dlouhodobé statistiky, žebříčky a porovnání pracují s **průměrem bodů na 1 hod**:
            $$\\varnothing/\\text{hod} = \\frac{\\text{Celkový počet nahraných bodů}}{\\text{Celkový počet odházených hodů}}$$
            Díky tomu má hodnota $\\varnothing 4.50$ stejnou váhu bez ohledu na to, v jakém formátu byla nahrána.
            """)
            
            st.markdown("---")
            st.markdown("### ⭐ 2. Výpočet Ligových bodů (Turnajový ranking)")
            st.markdown("""
            Ligové body neodráží pouze umístění na bedně, ale zohledňují **sílu konkurence** i **Ø/hod v daném turnaji** pomocí vyváženého rankingového vzorce:
            $$\\text{Body z turnaje} = \\sqrt{N} \\times \\frac{\\varnothing/\\text{hod}}{\\log_2(\\text{Umístění} + 3) / 2.0} + \\text{bonus za vyrovnanost toho turnaje}$$
            * $N$ = celkový počet hráčů na daném turnaji *(větší turnaj = větší zisk bodů)*.
            * $\\text{Umístění}$ = pořadí hráče na turnaji *(1. místo má dělitel 1.0, 2. místo 1.16, 3. místo 1.29 atd. pro plynulý a férový pokles)*.
            * $\\varnothing/\\text{hod}$ = průměr bodů na hod v daném turnaji *(místo hrubého součtu bodů, aby 10hodové a 15hodové turnaje měly stejnou váhu)*.
            * Bonus za vyrovnanost toho turnaje se přičítá za každý turnaj zvlášť (viz bod 5).
            * **Konstanta:** Výsledek je pro čitelnost vynásobený konstantou (řádově stovky jako dříve). Je stejná pro všechny hráče, takže **pořadí neovlivní**.
            * **Průměrování na turnaj:** Pro ligovou tabulku aktuálního ročníku se ligové body průměrují přes odehrané turnaje. Hráči tak nerostou body do nekonečna pouhou účastí, ale rozhoduje **stabilní kvalita výkonů**.
            """)

            st.markdown("---")
            st.markdown("### 🏆 3. Rozdělení do ligových kategorií")
            st.markdown("""
            * 🏆 **Master Liga:** Hráči s celkovým ligovým průměrem **vyšší než 4.00 bodu / hod**.
            * 🥈 **Challenge Liga:** Hráči s celkovým ligovým průměrem **do 4.00 bodu / hod**.
            """)

            st.markdown("---")
            st.markdown("### 🏅 4. Žebříček „Top 3 Liga“")
            st.markdown("""
            * **Motivace pravidelných hráčů:** Do celkového pořadí v *Top 3 Lize* se každému hráči započítávají **3 jeho nejlepší výsledky** (nejvyšší ligové body) z turnajů aktuálního ročníku.
            * **Pravidlo pro menší počet účastí:** Hráčům s 1 nebo 2 účastmi se započítává prostý součet bodů z turnajů, které skutečně odehráli (bez jakýchkoliv umělých trestných bodů).
            * **Proč Top 3?** Systém motivuje k pravidelné účasti a dává možnost vymazat nepovedený turnaj, zatímco efektivně řeší problém jednorázových návštěvníků s náhodně vysokým průměrem.
            """)

        with c_p2:

            st.markdown("### ⚖️ 5. Bonus za stabilitu a vyrovnanost hodů")
            st.markdown("""
            Kuželky jsou o přesnosti a stabilitě bez výkyvů.
            * **Směrodatná odchylka ($\\sigma$):** Měří rozptyl bodů mezi jednotlivými koly. Aby 10hodové a 15hodové turnaje měly stejnou váhu, přepočítává se $\\sigma$ na **15hodový ekvivalent** ($k / \\text{limit} \\times 15$).
            * **Ligový bonus:** Stabilizační bonus se počítá **za každý turnaj zvlášť**:
            $$\\text{Bonus turnaje} = \\max\\left(0, \\frac{50 - \\sigma_{\\text{turnaj}}}{20}\\right)$$
            Do celkového hodnocení hráče pak vstupuje jako **průměr turnajových bonusů** za aktuální ročník.
            * **🎯 Nejvyrovnanější hody turnaje:** Titul a kartu v *Historii turnajů* získává hráč s nejnižší odchylkou průměru na hod mezi jednotlivými koly turnaje.
            """)

            st.markdown("---")
            st.markdown("### 🚀 6. Skokan turnaje a Forma hráče")
            st.markdown("""
            Oceňujeme progres a relativní růst výkonnosti mezi jednotlivými turnaji:
            * **🚀 Skokan turnaje:** Hráč, který dosáhl největšího procentuálního zlepšení $\\varnothing/\\text{hod}$ oproti svému předchozímu odehranému turnaji:
            $$\\text{Zlepšení } \\% = \\frac{\\varnothing_{\\text{aktuální}} - \\varnothing_{\\text{předchozí}}}{\\varnothing_{\\text{předchozí}}} \\times 100$$
            Hodnocení podle procent dává férovou šanci i méně zkušeným hráčům, kteří na sobě zapracovali a udělali největší výkonnostní skok.  
            Hráč za tento skok navíc získává přímý bonus do ligových bodů: $\\text{Bonus} = \\max(0, \\text{Zlepšení } \\% / 10)$.  
            *(U prvního turnaje v historii nebo u nováčka se zobrazuje pomlčka, protože chybí srovnávací data).*
            * **Skokan a forma se počítají oproti poslední odehrané hře i napříč hranicí ročníku** (např. prosinec 2026 → první turnaj 2027), aby forma nikdy „nezamrzla“ na začátku roku.
            * **📈 Ukazatel formy (v profilu a tabulce):**
              * <span style="color:#28a745;font-weight:bold;">▲ Rostoucí forma:</span> Zlepšení průměru na hod o **+5.0 % a více**.
              * <span style="color:#dc3545;font-weight:bold;">▼ Klesající forma:</span> Pokles průměru na hod o **-5.0 % a více**.
              * <span style="color:#6c757d;font-weight:bold;">▬ Stabilní forma:</span> Výkon v toleranci $\\pm 5.0\\,\\%$.
            """, unsafe_allow_html=True)

            st.markdown("---")
            st.markdown("### 👑 7. Top rekordy (10 a 15 hodů)")
            st.markdown("""
            V síni slávy *Top rekordy* evidujeme historicky nejvyšší náhozy v jednom kole zvlášť pro formát **10 hodů** a zvlášť pro **15 hodů**.
            """)

            st.markdown("---")
            st.markdown("### 🗓️ 8. Ročníky a uzávěrky")
            st.markdown("""
            * **Žebříčky aktuálního ročníku:** *Ligová tabulka*, *Top 3 Liga*, *Průměr na hod* i rozdělení **Master/Challenge** platí pro aktuální ročník, který se odvozuje z data posledního odehraného turnaje.
            * **Napříč celou historií** probíhá: 🚀 Skokan, 📈 Forma, graf progresu, 👑 Top rekordy a 📜 Historie turnajů.
            * **Uzavřené ročníky** jsou k nahlédnutí v **🏛️ Ročníková uzávěrka** v záložce *Historie turnajů* (zamražené pamětní desky).
            * **Nikdo není trestán za neúčast** – započítávají se pouze turnaje, které hráč skutečně odehrál.
            """)

    # Patička (Footer)
    st.markdown("---")
    col_f1, col_f2 = st.columns([1, 4])
    with col_f1:
        if os.path.exists(logo_path):
            st.image(logo_path, width=160)
    with col_f2:
        st.markdown("""
        🚀 **Vibe Coder:** Jan Bugdol &nbsp;|&nbsp; 🏢 **Studio Galax** &nbsp;|&nbsp; 🤖 **Built with AI:** Claude & Gemini (Cline)  
        📧 **Připomínky, nápady & vylepšení:** [studiogalax.cz@gmail.com](mailto:studiogalax.cz@gmail.com?subject=Statistiky%20turnaje)
        """)

else:
    st.info("Žádná data k zobrazení.")