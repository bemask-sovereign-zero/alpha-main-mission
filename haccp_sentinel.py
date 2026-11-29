import json
import re
import base64
import urllib.request
from datetime import datetime
import streamlit as st
import pandas as pd

# ==============================================================================
# BEMASK - H.A.C.C.P. SENTINEL // THERMAL BIOSENSOR & ASL REGISTER POD
# CONCEIVED, DIRECTED & ENGINEERED BY ENRICO BRAGLIA // SOVEREIGN ZERO RAM
# ==============================================================================

st.set_page_config(
    page_title="BEMASK - HACCP SENTINEL // ENRICO BRAGLIA",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700;800;900&family=Share+Tech+Mono&display=swap');

.stApp {
    background-color: #080A0F;
    background-image: radial-gradient(circle at 50% 14%, rgba(6, 182, 212, 0.10) 0%, #080A0F 74%);
    color: #F8FAFC;
    font-family: 'Orbitron', sans-serif;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 0.8rem; max-width: 96% !important; }

.haccp-header {
    background: linear-gradient(90deg, #0D121A 0%, #102530 50%, #0D121A 100%);
    border: 1px solid #38BDF8;
    border-left: 6px solid #F59E0B;
    padding: 13px 18px;
    border-radius: 3px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    box-shadow: 0 0 26px rgba(56, 189, 248, 0.18);
}
.h-title { font-size: 18px; font-weight: 900; color: #FFFFFF; letter-spacing: 1.4px; }
.h-sub { font-size: 10.5px; color: #38BDF8; font-family: 'Share Tech Mono', monospace; margin-top: 3px; }

.fridge-card {
    background-color: #101319;
    border: 1px solid #263244;
    border-radius: 4px;
    padding: 12px 14px;
    margin-bottom: 8px;
    transition: all 0.2s ease;
}
.fc-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.fc-name { font-size: 11.5px; font-weight: 900; color: #FFFFFF; letter-spacing: 0.7px; }
.fc-range { font-size: 9.5px; font-family: 'Share Tech Mono', monospace; color: #94A3B8; white-space: nowrap; }
.fc-temp { font-size: 25px; font-weight: 900; margin: 6px 0 4px 0; font-family: 'Share Tech Mono', monospace; }
.fc-badge { font-size: 9.5px; font-weight: 800; font-family: 'Share Tech Mono', monospace; padding: 2px 7px; border-radius: 2px; display: inline-block; }

.kpi-box {
    background-color: #101319;
    border: 1px solid #263244;
    border-left: 4px solid #F59E0B;
    padding: 11px 14px;
    border-radius: 3px;
    margin-bottom: 10px;
}
.kpi-lbl { font-size: 9.5px; color: #94A3B8; font-family: 'Share Tech Mono', monospace; letter-spacing: 0.8px; }
.kpi-val { font-size: 19px; font-weight: 900; color: #FFFFFF; margin-top: 3px; }

div.stButton > button {
    background-color: #121923 !important;
    color: #F8FAFC !important;
    border: 1px solid #38BDF8 !important;
    font-family: 'Orbitron', sans-serif !important;
    font-size: 10.5px !important;
    font-weight: 800 !important;
    min-height: 42px !important;
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.14) !important;
}
div.stButton > button:hover {
    border-color: #F59E0B !important;
    color: #F59E0B !important;
}
</style>
""", unsafe_allow_html=True)

# --- 1. CARTUCCIA OPERATIVA DEFAULT (RELAIS TORRE DI SAN GIOVANNI · COLLEVALENZA) ---
DEFAULT_CARTUCCIA = {
    "struttura_nome": "RELAIS TORRE DI SAN GIOVANNI",
    "localita": "COLLEVALENZA · TODI (PG)",
    "lat": 42.749,
    "lon": 12.404,
    "ciclo_giorni": 14,
    "operatori": {
        "1024": "ROSARY (DIREZIONE)",
        "2048": "CHEF CUCINA",
        "3096": "OPERATORE SALA / BAR"
    },
    "stazioni": [
        {"id": "S01", "nome": "FRIGO 1 · CUCINA PRINCIPALE", "tipo": "POSITIVO", "min_c": 0.0, "max_c": 4.0, "temp_attuale": 3.4, "rilevato": True},
        {"id": "S02", "nome": "FRIGO 2 · ANTIPASTI & FRESCHI", "tipo": "POSITIVO", "min_c": 0.0, "max_c": 4.0, "temp_attuale": 3.8, "rilevato": True},
        {"id": "S03", "nome": "CELLA POSITIVA · CARNI & LATTICINI", "tipo": "POSITIVO", "min_c": 0.0, "max_c": 4.0, "temp_attuale": 2.9, "rilevato": True},
        {"id": "S04", "nome": "CONGELATORE 1 · NEGATIVO", "tipo": "NEGATIVO", "min_c": -24.0, "max_c": -15.0, "temp_attuale": -19.2, "rilevato": True},
        {"id": "S05", "nome": "ABBATTITORE · CICLO NEGATIVO", "tipo": "NEGATIVO", "min_c": -25.0, "max_c": -18.0, "temp_attuale": -20.5, "rilevato": True},
        {"id": "S06", "nome": "VETRINA BIBITE & CANTINA BAR", "tipo": "CANTINA", "min_c": 4.0, "max_c": 14.0, "temp_attuale": 8.0, "rilevato": True},
    ]
}

if "haccp_cfg" not in st.session_state:
    st.session_state["haccp_cfg"] = json.loads(json.dumps(DEFAULT_CARTUCCIA))
if "haccp_log" not in st.session_state:
    st.session_state["haccp_log"] = []
if "haccp_last_ai_feedback" not in st.session_state:
    st.session_state["haccp_last_ai_feedback"] = ""
if "haccp_gemini_key" not in st.session_state:
    try:
        st.session_state["haccp_gemini_key"] = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        st.session_state["haccp_gemini_key"] = ""

cfg = st.session_state["haccp_cfg"]

# --- 2. CALLBACK SINCRONIZZAZIONE IMMEDIATA INPUT MANUALE -> SEMAFORO ---
def sync_manual_temp(staz_idx):
    try:
        staz = st.session_state["haccp_cfg"]["stazioni"][staz_idx]
        s_id = staz["id"]
        val = st.session_state[f"num_{s_id}"]
        staz["temp_attuale"] = round(float(val), 1)
        staz["rilevato"] = True
    except Exception:
        pass

# --- 3. TELEMETRIA METEO AMBIENTALE LOCALE (OPEN-METEO) ---
@st.cache_data(ttl=1800, show_spinner=False)
def get_local_ambient_temp(lat_v, lon_v):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat_v}&longitude={lon_v}&current=temperature_2m,relative_humidity_2m&timezone=Europe%2FRome"
        req = urllib.request.Request(url, headers={"User-Agent": "BEMASK-HACCP/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            d = json.loads(resp.read().decode("utf-8")).get("current", {})
            return f"{d.get('temperature_2m', '--')}°C · UR {d.get('relative_humidity_2m', '--')}%"
    except Exception:
        return "TELEMETRIA LOCALE ATTIVA"

# --- 4. AUTODISCOVERY MODELLI + MOTORE AI VOCALE & OCR DISPLAY IN RAM ---
def discover_gemini_models(clean_key):
    candidates = []
    for ver in ["v1beta", "v1"]:
        try:
            url = f"https://generativelanguage.googleapis.com/{ver}/models?key={clean_key}"
            req = urllib.request.Request(url, headers={"User-Agent": "BEMASK-HACCP/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                models = json.loads(resp.read().decode("utf-8")).get("models", [])
                for m in models:
                    if "generateContent" in m.get("supportedGenerationMethods", []):
                        m_name = m.get("name", "").replace("models/", "")
                        if "flash" in m_name.lower() or "pro" in m_name.lower():
                            candidates.append((ver, m_name))
        except Exception:
            pass
    for fallback in [("v1beta", "gemini-2.5-flash"), ("v1beta", "gemini-2.5-pro"), ("v1beta", "gemini-flash-latest")]:
        if fallback not in candidates:
            candidates.append(fallback)
    return candidates

def analyze_haccp_media_in_ram(media_bytes, mime_type, api_key, stazioni_list):
    clean_key = str(api_key).strip()
    if len(clean_key) < 15:
        return None, "Chiave Google AI Studio (AIzaSy...) mancante: incollala nel campo qui sopra o nei Secrets di Streamlit."

    b64_data = base64.b64encode(media_bytes).decode("utf-8")
    nomi_stazioni = [f"{s['id']} -> {s['nome']}" for s in stazioni_list]
    prompt = (
        "Sei un ispettore HACCP. Ascolta attentamente questa nota vocale oppure leggi il display digitale del frigorifero/congelatore nella foto. "
        f"Mappa delle stazioni della struttura: {json.dumps(nomi_stazioni, ensure_ascii=False)}. "
        "Regole di conversione: 'meno 19 e 2' = -19.2; 'tre e quattro' = 3.4; 'meno 21' = -21.0. "
        "Restituisci SOLO le stazioni effettivamente nominate nell'audio o visibili nella foto (se nella foto c'è un solo display senza nome, abbinalo a S01 o alla stazione più coerente con la temperatura). "
        "Rispondi ESCLUSIVAMENTE con un JSON valido in questo formato: "
        "{\"trascrizione\": \"breve sintesi di ciò che hai sentito/letto\", \"rilevazioni\": [{\"id\": \"S01\", \"nome\": \"FRIGO 1\", \"temp\": 3.4}]}"
    )
    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime_type, "data": b64_data}}
            ]
        }]
    }
    err_last = ""
    for ver, model in discover_gemini_models(clean_key):
        try:
            url = f"https://generativelanguage.googleapis.com/{ver}/models/{model}:generateContent?key={clean_key}"
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=22) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                raw = data["candidates"][0]["content"]["parts"][0]["text"]
                clean_j = re.sub(r"```json|```", "", raw).strip()
                m = re.search(r"\{.*\}", clean_j, re.DOTALL)
                if m:
                    clean_j = m.group(0)
                return json.loads(clean_j), None
        except Exception as e:
            err_last = f"{model}: {str(e)}"
    return None, f"Lettura AI non riuscita ({err_last})."

def apply_ai_detections(res_json, stazioni_list):
    rilevazioni = res_json.get("rilevazioni", [])
    aggiornate = []
    for item in rilevazioni:
        target_id = str(item.get("id", "")).strip().upper()
        target_nome = str(item.get("nome", "")).strip().upper()
        try:
            nuova_temp = round(float(str(item.get("temp")).replace(",", ".")), 1)
        except Exception:
            continue

        matched_staz = None
        for s in stazioni_list:
            if s["id"].upper() == target_id:
                matched_staz = s
                break
        if matched_staz is None and target_nome:
            for s in stazioni_list:
                if target_nome in s["nome"].upper() or any(w in s["nome"].upper() for w in target_nome.split() if len(w) > 3):
                    matched_staz = s
                    break
        if matched_staz is not None:
            matched_staz["temp_attuale"] = nuova_temp
            matched_staz["rilevato"] = True
            st.session_state[f"num_{matched_staz['id']}"] = nuova_temp
            aggiornate.append(f"{matched_staz['nome']} → {nuova_temp:+.1f}°C")
    return aggiornate

# --- 5. HEADER FLUO CON GEOLOCALIZZAZIONE ---
MESI_IT = ["GEN", "FEB", "MAR", "APR", "MAG", "GIU", "LUG", "AGO", "SET", "OTT", "NOV", "DIC"]
GIORNI_IT = ["LUNEDÌ", "MARTEDÌ", "MERCOLEDÌ", "GIOVEDÌ", "VENERDÌ", "SABATO", "DOMENICA"]
oggi_dt = datetime.now()
data_it_str = f"{GIORNI_IT[oggi_dt.weekday()]} {oggi_dt.day:02d} {MESI_IT[oggi_dt.month - 1]} {oggi_dt.year} · {oggi_dt.strftime('%H:%M')}"
ambient_meteo = get_local_ambient_temp(cfg["lat"], cfg["lon"])

st.markdown(f"""
<div class="haccp-header">
    <div>
        <div class="h-title">◈ {cfg['struttura_nome']} // HACCP SENTINEL</div>
        <div class="h-sub">
            STAZIONE: <strong style="color:#10B981;">{cfg['localita']}</strong> ({cfg['lat']:.3f}°N · {cfg['lon']:.3f}°E) | ESTERNO: <strong style="color:#F59E0B;">{ambient_meteo}</strong> | REG. CE 852/2004
        </div>
    </div>
    <div style="font-family:'Share Tech Mono', monospace; font-size:12.5px; color:#F59E0B; font-weight:900;">
        {data_it_str}
    </div>
</div>
""", unsafe_allow_html=True)

tab_giro, tab_registro, tab_cfg = st.tabs([
    "🎙️ 1. GIRO CELLE LIVE (VOCE MULTI-CLIP · FOTO · SEMAFORO)",
    "📋 2. REGISTRO & STAMPA UFFICIALE ASL (CICLO 14/30 GG)",
    "⚙️ 3. CARTUCCIA STRUTTURA (PERSONALIZZA MACCHINE & PIN)"
])

# ==============================================================================
# TAB 1: GIRO CELLE CON VOCE MULTI-CLIP, FOTO POSTERIORE DISPLAY & SEMAFORO
# ==============================================================================
with tab_giro:
    if not st.session_state["haccp_gemini_key"]:
        key_inline = st.text_input("🔑 Incolla qui la chiave Google AI Studio (AIzaSy...) e premi Invio sulla tastiera:", type="password", key="inline_key_input")
        if key_inline.strip():
            st.session_state["haccp_gemini_key"] = key_inline.strip()
            st.rerun()

    top_t1, top_t2, top_t3 = st.columns([1.2, 1.2, 1.6])
    turno_sel = top_t1.selectbox("⏱️ Turno Normativo:", ["☀️ MATTINA · APERTURA", "🌙 SERA · CHIUSURA"])
    pin_op = top_t2.text_input("🔑 PIN Operatore (4 cifre):", type="password", placeholder="••••", max_chars=4)
    operatore_nome = cfg["operatori"].get(pin_op.strip(), "INSERISCI PIN (ES. 1024)")
    badge_op_col = "#10B981" if pin_op.strip() in cfg["operatori"] else "#F59E0B"
    top_t3.markdown(f"""
    <div class="kpi-box" style="border-left-color:{badge_op_col}; padding:8px 12px; margin-top:4px;">
        <div class="kpi-lbl">FIRMATARIO TURNO</div>
        <div class="kpi-val" style="font-size:14px; color:{badge_op_col};">{operatore_nome}</div>
    </div>
    """, unsafe_allow_html=True)

    m_c1, m_c2 = st.columns(2)
    with m_c1:
        audio_clip = st.audio_input("🎙️ NOTA VOCALE MULTI-CLIP (Detta le temperature camminando)")
        if audio_clip is not None:
            if st.button("⚡ ELABORA CLIP VOCALE E COMPILA GRIGLIA", use_container_width=True):
                with st.spinner("🤖 Analisi vocale in RAM..."):
                    res, err = analyze_haccp_media_in_ram(audio_clip.getvalue(), "audio/wav", st.session_state["haccp_gemini_key"], cfg["stazioni"])
                if res:
                    trasc = res.get("trascrizione", "")
                    aggiornate = apply_ai_detections(res, cfg["stazioni"])
                    if aggiornate:
                        st.session_state["haccp_last_ai_feedback"] = f"✅ RILEVATO ({trasc}): " + " | ".join(aggiornate)
                    else:
                        st.session_state["haccp_last_ai_feedback"] = f"⚠️ Audio trascritto ('{trasc}'), ma nessuna stazione riconosciuta. Nomina il frigo/congelatore e i gradi."
                    st.rerun()
                else:
                    st.warning(err)

    with m_c2:
        cam_led = st.file_uploader("📸 SCATTA FOTO DISPLAY FRIGO (FOTOCAMERA POSTERIORE)", type=["jpg", "jpeg", "png"], key="cam_led_rear")
        if cam_led is not None:
            if st.button("👁️ LEGGI DISPLAY LED CON VISION AI", use_container_width=True):
                with st.spinner("👁️ Lettura ottica display LED in RAM..."):
                    res, err = analyze_haccp_media_in_ram(cam_led.getvalue(), "image/jpeg", st.session_state["haccp_gemini_key"], cfg["stazioni"])
                if res:
                    trasc = res.get("trascrizione", "")
                    aggiornate = apply_ai_detections(res, cfg["stazioni"])
                    if aggiornate:
                        st.session_state["haccp_last_ai_feedback"] = f"✅ DISPLAY LED ({trasc}): " + " | ".join(aggiornate)
                    else:
                        st.session_state["haccp_last_ai_feedback"] = f"⚠️ Foto analizzata ('{trasc}'), ma valore non associato."
                    st.rerun()
                else:
                    st.warning(err)

    if st.session_state["haccp_last_ai_feedback"]:
        st.info(st.session_state["haccp_last_ai_feedback"])

    st.markdown("##### ❄️ SEMAFORO STAZIONI DEL FREDDO (TOCCA + / - O INSERISCI AL DECIMALE)")
    anomalie_attive = []
    cols_grid = st.columns(3)
    for idx, s in enumerate(cfg["stazioni"]):
        try:
            t_val = round(float(s.get("temp_attuale", 0.0)), 1)
            min_v = float(s.get("min_c", 0.0))
            max_v = float(s.get("max_c", 4.0))
        except Exception:
            t_val, min_v, max_v = 0.0, 0.0, 4.0

        in_range = (min_v <= t_val <= max_v)
        if in_range:
            b_col = "#38BDF8" if str(s.get("tipo", "")).upper() == "NEGATIVO" else "#10B981"
            stato_txt = "✔ IN SOGLIA NOMINALE"
            bg_card = "#101319"
        else:
            b_col = "#EF4444"
            stato_txt = "🚨 FUORI SOGLIA · VERIFICARE"
            bg_card = "#240C10"
            anomalie_attive.append(f"{s['nome']} ({t_val:+.1f}°C · limite {min_v:+.0f}°/{max_v:+.0f}°C)")

        with cols_grid[idx % 3]:
            st.markdown(f"""
            <div class="fridge-card" style="background-color:{bg_card}; border-left: 5px solid {b_col}; border-top: 1px solid {b_col}; box-shadow: inset 0 0 18px rgba(0,0,0,0.55);">
                <div class="fc-top">
                    <span class="fc-name">{s['nome']}</span>
                    <span class="fc-range">[{min_v:+.0f}° / {max_v:+.0f}°C]</span>
                </div>
                <div class="fc-temp" style="color:{b_col};">{t_val:+.1f} °C</div>
                <span class="fc-badge" style="background:{b_col}22; color:{b_col}; border:1px solid {b_col};">{stato_txt}</span>
            </div>
            """, unsafe_allow_html=True)

            if f"num_{s['id']}" not in st.session_state:
                st.session_state[f"num_{s['id']}"] = t_val

            st.number_input(
                f"Regola {s['id']}",
                min_value=-40.0,
                max_value=30.0,
                step=0.1,
                format="%.1f",
                key=f"num_{s['id']}",
                on_change=sync_manual_temp,
                args=(idx,),
                label_visibility="collapsed"
            )

    nota_corr = ""
    if anomalie_attive:
        st.error(f"🚨 ALLARME TERMICO ATTIVO: {' | '.join(anomalie_attive)}")
        nota_corr = st.text_input("🛠️ Azione Correttiva Obbligatoria (es. Sbrinamento in corso / Guarnizione controllata):", value="Sbrinamento automatico in corso, ricontrollo tra 30 min")

    if st.button("🔏 FIRMA CON PIN E REGISTRA GIRO CELLE NEL REGISTRO ASL", use_container_width=True):
        if pin_op.strip() not in cfg["operatori"]:
            st.error("Inserisci un PIN Operatore valido (1024, 2048 o 3096) prima di firmare.")
        else:
            record = {
                "data": datetime.now().strftime("%Y-%m-%d"),
                "ora": datetime.now().strftime("%H:%M"),
                "turno": turno_sel,
                "operatore": operatore_nome,
                "esito": "ALERT" if anomalie_attive else "OK",
                "azione_correttiva": nota_corr if anomalie_attive else "Nessuna",
                "dettaglio": {s["nome"]: s["temp_attuale"] for s in cfg["stazioni"]}
            }
            st.session_state["haccp_log"].append(record)
            st.success(f"✅ Giro Celle ({turno_sel}) firmato da {operatore_nome} e archiviato!")

# ==============================================================================
# TAB 2: REGISTRO STORICO & STAMPA UFFICIALE A4 PER L'ASL
# ==============================================================================
with tab_registro:
    giorni_registrati = len(set(r["data"] for r in st.session_state["haccp_log"]))
    ciclo_max = int(cfg.get("ciclo_giorni", 14))
    if giorni_registrati >= ciclo_max - 2 and giorni_registrati > 0:
        st.warning(f"⚠️ FINESTRA {ciclo_max} GIORNI QUASI COMPLETA ({giorni_registrati}/{ciclo_max} gg): scarica e stampa il Registro Ufficiale ASL!")

    r_c1, r_c2 = st.columns(2)
    with r_c1:
        log_json = json.dumps(st.session_state["haccp_log"], indent=2, ensure_ascii=False)
        st.download_button("💾 SALVA STORICO LOCALE (.JSON)", log_json, file_name=f"haccp_log_{datetime.now().strftime('%Y%m%d')}.json", mime="application/json", use_container_width=True)
    with r_c2:
        righe_html = ""
        for r in st.session_state["haccp_log"]:
            det_str = " | ".join([f"{k}: <b>{v:+.1f}°C</b>" for k, v in r["dettaglio"].items()])
            col_es = "#b91c1c" if r["esito"] == "ALERT" else "#047857"
            righe_html += f"<tr><td>{r['data']} {r['ora']}</td><td>{r['turno']}</td><td>{det_str}</td><td style='color:{col_es};font-weight:bold;'>{r['esito']} ({r['azione_correttiva']})</td><td>{r['operatore']}</td></tr>"
        if not righe_html:
            det_now = " | ".join([f"{s['nome']}: <b>{s['temp_attuale']:+.1f}°C</b>" for s in cfg["stazioni"]])
            righe_html = f"<tr><td>{datetime.now().strftime('%Y-%m-%d %H:%M')}</td><td>ANTEPRIMA CORRENTE</td><td>{det_now}</td><td>OK</td><td>{cfg['operatori'].get('1024','DIREZIONE')}</td></tr>"

        html_asl = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Registro HACCP - {cfg['struttura_nome']}</title>
        <style>body{{font-family:Arial,sans-serif;padding:24px;color:#111}}h2{{margin-bottom:4px}}table{{width:100%;border-collapse:collapse;margin-top:16px;font-size:12px}}th,td{{border:1px solid #333;padding:8px;text-align:left}}th{{background:#eee}}</style></head>
        <body><h2>REGISTRO AUTOCONTROLLO TEMPERATURE HACCP (REG. CE 852/2004)</h2>
        <div><strong>Struttura:</strong> {cfg['struttura_nome']} — {cfg['localita']} | <strong>Ciclo Registro:</strong> {ciclo_max} Giorni</div>
        <table><thead><tr><th>Data / Ora</th><th>Turno</th><th>Rilevazioni Stazioni del Freddo</th><th>Esito / Azioni Correttive</th><th>Firma PIN Operatore</th></tr></thead>
        <tbody>{righe_html}</tbody></table><p style="margin-top:24px;font-size:11px;color:#555;">Documento generato da BEMASK Sovereign Zero // Enrico Braglia</p></body></html>"""

        st.download_button("🖨️ GENERA FOGLIO UFFICIALE ASL (.HTML STAMPA A4)", html_asl, file_name=f"Registro_ASL_{cfg['struttura_nome'].replace(' ','_')}.html", mime="text/html", use_container_width=True)

    if st.session_state["haccp_log"]:
        st.dataframe(pd.DataFrame(st.session_state["haccp_log"]), use_container_width=True, hide_index=True)
    else:
        st.info("Nessun giro celle ancora firmato in questa sessione. Vai nella Tab 1, inserisci il PIN (es. 1024) e firma il primo turno!")

# ==============================================================================
# TAB 3: CONFIGURATORE CARTUCCIA STRUTTURA (DAL VIVO CON IL CLIENTE)
# ==============================================================================
with tab_cfg:
    st.markdown("##### ⚙️ CONFIGURA REALTÀ OPERATIVA DELLA STRUTTURA")
    g1, g2, g3 = st.columns([1.8, 1.5, 0.7])
    cfg["struttura_nome"] = g1.text_input("Nome Struttura:", value=cfg["struttura_nome"])
    cfg["localita"] = g2.text_input("Località / Comune:", value=cfg["localita"])
    cfg["ciclo_giorni"] = g3.selectbox("Ciclo Registro (gg):", [14, 30], index=0 if cfg["ciclo_giorni"] == 14 else 1)

    st.session_state["haccp_gemini_key"] = st.text_input("🤖 Chiave Google AI Studio (AIzaSy...) per Voce & Foto LED:", value=st.session_state["haccp_gemini_key"], type="password")

    st.markdown("**Mappa Stazioni del Freddo (aggiungi o rinomina i frigoriferi/congelatori del cliente):**")
    df_staz = pd.DataFrame(cfg["stazioni"])
    ed_staz = st.data_editor(
        df_staz, num_rows="dynamic", use_container_width=True, hide_index=True,
        column_config={
            "id": st.column_config.TextColumn("ID", width="small"),
            "nome": st.column_config.TextColumn("NOME MACCHINA / CELLA", width="large"),
            "tipo": st.column_config.SelectboxColumn("REGIME", options=["POSITIVO", "NEGATIVO", "CANTINA"]),
            "min_c": st.column_config.NumberColumn("MIN (°C)", format="%.1f"),
            "max_c": st.column_config.NumberColumn("MAX (°C)", format="%.1f"),
            "temp_attuale": st.column_config.NumberColumn("TEMP ATTUALE", format="%.1f"),
        },
        key="editor_cartuccia_haccp"
    )
    if not ed_staz.equals(df_staz):
        cfg["stazioni"] = ed_staz.to_dict("records")
        for s in cfg["stazioni"]:
            try:
                st.session_state[f"num_{s['id']}"] = round(float(s["temp_attuale"]), 1)
            except Exception:
                pass
        st.rerun()

    c_exp1, c_exp2 = st.columns(2)
    with c_exp1:
        cart_json = json.dumps(cfg, indent=2, ensure_ascii=False)
        st.download_button("💾 ESPORTA CARTUCCIA CLIENTE (.JSON)", cart_json, file_name=f"cartuccia_{cfg['struttura_nome'].lower().replace(' ','_')}.json", mime="application/json", use_container_width=True)
    with c_exp2:
        up_cart = st.file_uploader("📂 Carica Cartuccia Cliente (.json)", type=["json"], label_visibility="collapsed")
        if up_cart is not None:
            try:
                loaded_c = json.loads(up_cart.getvalue().decode("utf-8"))
                if isinstance(loaded_c, dict) and "stazioni" in loaded_c:
                    st.session_state["haccp_cfg"] = loaded_c
                    for s in loaded_c["stazioni"]:
                        st.session_state[f"num_{s['id']}"] = round(float(s["temp_attuale"]), 1)
                    st.toast("✅ Cartuccia struttura caricata!")
                    st.rerun()
            except Exception:
                st.error("File Cartuccia non valido.")

st.markdown("""
<div style="margin-top:24px; padding:10px; border-top:1px solid #263244; text-align:center; font-family:'Share Tech Mono', monospace; font-size:10px; color:#64748B;">
    ◈ <strong style="color:#F59E0B;">BEMASK SOVEREIGN ARCHITECTURE</strong> · CONCEIVED, DIRECTED & ENGINEERED BY <strong style="color:#E2E8F0;">ENRICO BRAGLIA</strong> · ZERO-TRUST RAM ◈
</div>
""", unsafe_allow_html=True)
