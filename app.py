import os
import re
import json
import zipfile
import unicodedata
from datetime import datetime, date, timedelta
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
import google.generativeai as genai
from PIL import Image

try:
    import gspread
    from google.oauth2.service_account import Credentials
    TIENE_GSPREAD = True
except Exception:
    TIENE_GSPREAD = False

# ==============================================================================
# 1. CONFIGURACIÓN DE PÁGINA Y CSS RESPONSIVE (MÓVIL + ESCRITORIO)
# ==============================================================================
st.set_page_config(
    page_title="Desencadenado Pro",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown(
    """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: transparent;}

    .block-container {
        padding-top: 1.0rem !important;
        padding-bottom: 5.5rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        max-width: 1100px;
    }

    div[data-baseweb="tab-list"] {
        gap: 4px !important;
        justify-content: space-between;
    }
    button[data-baseweb="tab"] {
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        padding: 8px 10px !important;
        flex: 1 1 auto !important;
        white-space: nowrap !important;
    }

    div[data-baseweb="select"] > div {
        min-height: 42px !important;
        height: auto !important;
    }
    div[data-baseweb="select"] span,
    li[role="option"],
    li[role="option"] span {
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        line-height: 1.3 !important;
    }

    .exercise-card {
        background: linear-gradient(145deg, #161B22 0%, #1C2330 100%);
        border: 1px solid #2D3748;
        border-left: 4px solid #F97316;
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 8px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.28);
    }
    .exercise-card-done {
        border-left: 4px solid #10B981 !important;
        background: linear-gradient(145deg, #111F1B 0%, #162823 100%);
    }
    .exercise-title {
        font-size: 1.06rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 4px;
        line-height: 1.25;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin: 6px 0 8px 0;
    }
    .pill {
        background: #242E3F;
        color: #E2E8F0;
        padding: 3px 9px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        border: 1px solid #334155;
    }
    .pill-accent {
        background: rgba(249, 115, 22, 0.16);
        color: #FDBA74;
        border: 1px solid rgba(249, 115, 22, 0.45);
    }
    .cue-box {
        background: rgba(15, 23, 42, 0.65);
        border-radius: 8px;
        padding: 8px 11px;
        font-size: 0.84rem;
        color: #CBD5E1;
        margin-top: 6px;
        line-height: 1.35;
    }

    div[data-testid="stMetric"] {
        background: #161B22;
        border: 1px solid #2D3748;
        border-radius: 12px;
        padding: 10px 12px;
    }

    .stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        min-height: 44px;
    }

    @media (max-width: 640px) {
        h1 { font-size: 1.55rem !important; }
        h3 { font-size: 1.15rem !important; }
        button[data-baseweb="tab"] {
            font-size: 0.80rem !important;
            padding: 8px 6px !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ==============================================================================
# 2. PROGRESIONES OFICIALES DE "DESENCADENADO" (5 PATRONES x 5 NIVELES N1-N5)
# ==============================================================================
PROGRESIONES_LIBRO = {
    "Flexiones": [
        {"nivel": 1, "nombre": "N1. Flexión manos elevadas (mesa / pared)", "foto": "01_Flexion_N1_Manos_Elevadas_Mesa.jpg"},
        {"nivel": 2, "nombre": "N2. Flexión de rodillas", "foto": "01_Flexion_N2_De_Rodillas.jpg"},
        {"nivel": 3, "nombre": "N3. Flexión clásica", "foto": "01_Flexion_N3_Clasica.jpg"},
        {"nivel": 4, "nombre": "N4. Flexión con pies elevados", "foto": "01_Flexion_N4_Pies_Elevados.jpg"},
        {"nivel": 5, "nombre": "N5. Flexión con una mano", "foto": "01_Flexion_N5_Con_Una_Mano.jpg"},
    ],
    "Vertical": [
        {"nivel": 1, "nombre": "N1. Flexión vertical sobre cabeza", "foto": "02_Vertical_N1_Sobre_Cabeza.jpg"},
        {"nivel": 2, "nombre": "N2. Pino contra pared / Escalando pared", "foto": "02_Vertical_N2_Sobre_Manos_Pino_Pared.jpg"},
        {"nivel": 3, "nombre": "N3. Semi flexión vertical en silla", "foto": "02_Vertical_N3_Semi_Flexion_Vertical_Silla.jpg"},
        {"nivel": 4, "nombre": "N4. Flexión vertical en pared", "foto": "02_Vertical_N4_Flexion_Vertical_Pared.jpg"},
        {"nivel": 5, "nombre": "N5. Flexión vertical profunda", "foto": "02_Vertical_N5_Flexion_Vertical_Profunda.jpg"},
    ],
    "Dominadas": [
        {"nivel": 1, "nombre": "N1. Colgarse activo y flexionado", "foto": "03_Dominada_N1_Colgarse_Activo_Y_Flexionado.jpg"},
        {"nivel": 2, "nombre": "N2. Dominada asistida con silla", "foto": "03_Dominada_N2_Asistida_Con_Silla.jpg"},
        {"nivel": 3, "nombre": "N3. Dominada clásica", "foto": "03_Dominada_N3_Clasica.jpg"},
        {"nivel": 4, "nombre": "N4. Dominada a mano y media", "foto": "03_Dominada_N4_Mano_Y_Media.jpg"},
        {"nivel": 5, "nombre": "N5. Dominada con una mano", "foto": "03_Dominada_N5_Con_Una_Mano.jpg"},
    ],
    "Sentadillas": [
        {"nivel": 1, "nombre": "N1. Media sentadilla con apoyo en silla", "foto": "04_Sentadilla_N1_Media_Con_Apoyo_Silla.jpg"},
        {"nivel": 2, "nombre": "N2. Sentadilla completa con apoyo", "foto": "04_Sentadilla_N2_Completa_Con_Apoyo.jpg"},
        {"nivel": 3, "nombre": "N3. Sentadilla tradicional profunda", "foto": "04_Sentadilla_N3_Tradicional_Profunda.jpg"},
        {"nivel": 4, "nombre": "N4. Sentadilla a una pierna asistida", "foto": "04_Sentadilla_N4_Una_Pierna_Asistida.jpg"},
        {"nivel": 5, "nombre": "N5. Sentadilla a una pierna (Pistol Squat)", "foto": "04_Sentadilla_N5_Una_Pierna_Pistol_Squat.jpg"},
    ],
    "Core": [
        {"nivel": 1, "nombre": "N1. Abdominales en silla", "foto": "05_Core_N1_Abdominales_En_Silla.jpg"},
        {"nivel": 2, "nombre": "N2. Levantamiento piernas suelo encogidas", "foto": "05_Core_N2_Levantamiento_Piernas_Suelo_Encogidas.jpg"},
        {"nivel": 3, "nombre": "N3. Levantamiento piernas suelo estiradas", "foto": "05_Core_N3_Levantamiento_Piernas_Suelo_Estiradas.jpg"},
        {"nivel": 4, "nombre": "N4. Levantamiento piernas colgado encogidas", "foto": "05_Core_N4_Levantamiento_Piernas_Colgado_Encogidas.jpg"},
        {"nivel": 5, "nombre": "N5. Levantamiento piernas colgado estiradas", "foto": "05_Core_N5_Levantamiento_Piernas_Colgado_Estiradas.jpg"},
    ]
}

NIVELES_PREAJUSTE = {
    "Personalizado (elegir por patrón)": None,
    "N1 — Principiante (todos en N1)": 1,
    "N2 — Básico (todos en N2)": 2,
    "N3 — Intermedio (todos en N3)": 3,
    "N4 — Avanzado (todos en N4)": 4,
    "N5 — Experto / Élite (todos en N5)": 5,
}

PREFIJOS_PATRON = {
    "flexiones": "01_flexion",
    "empuje": "01_flexion",
    "vertical": "02_vertical",
    "empuje vertical": "02_vertical",
    "hombro": "02_vertical",
    "dominadas": "03_dominada",
    "tiron": "03_dominada",
    "sentadillas": "04_sentadilla",
    "pierna": "04_sentadilla",
    "core": "05_core",
    "abdomen": "05_core",
    "completo": "06_completo",
    "metabolico": "06_completo",
    "handstand": "07_",
    "pino": "02_vertical",
}

SINONIMOS_BUSQUEDA = {
    "inclinada": "manos elevadas mesa",
    "inclinadas": "manos elevadas mesa",
    "declinada": "pies elevados",
    "declinadas": "pies elevados",
    "diamante": "manos juntas diamante",
    "fondos": "fondos dips",
    "dips": "fondos dips",
    "pica": "semi flexion vertical silla",
    "hspu": "flexion vertical pared",
    "remo": "dominada horizontal",
    "remos": "dominada horizontal",
    "invertido": "horizontal barra escoba sillas",
    "pull": "dominada clasica",
    "chin": "dominada agarre supino",
    "elevaciones": "levantamiento piernas",
    "elevacion": "levantamiento piernas",
    "rodillas": "encogidas",
    "toes": "pies manos barra",
    "dragon": "bandera dragon flag",
    "rueda": "rueda abdominal",
    "plancha": "plancha isometrica",
    "pistol": "una pierna pistol squat",
    "bulgara": "sentadilla bulgara",
    "mountain": "escaladores",
    "climbers": "escaladores",
}

# ==============================================================================
# 3. BIBLIOTECA AUTOMÁTICA DE FOTOS Y MOTOR DE EMPAREJAMIENTO POR CATEGORÍA
# ==============================================================================
CARPETA_FOTOS_EXTRAIDAS = "fotos_ejercicios_extraidas"
EXTENSIONES_IMG = (".jpg", ".jpeg", ".png", ".webp")
STOPWORDS = {"con", "una", "uno", "las", "los", "del", "para", "por", "sin", "sobre", "desde", "hacia", "tipo", "nivel"}

def normalizar_texto(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()

def raiz_palabra(p):
    if len(p) > 6:
        return p[:6]
    if len(p) > 4 and p.endswith("es"):
        return p[:-2]
    if len(p) > 3 and p.endswith("s"):
        return p[:-1]
    return p

@st.cache_resource
def preparar_fotos_ejercicios():
    os.makedirs(CARPETA_FOTOS_EXTRAIDAS, exist_ok=True)
    for raiz, _, archivos in os.walk("."):
        if ".git" in raiz or "__MACOSX" in raiz:
            continue
        for f in archivos:
            if f.lower().endswith(".zip"):
                ruta_zip = os.path.join(raiz, f)
                try:
                    with zipfile.ZipFile(ruta_zip, "r") as z:
                        for member in z.namelist():
                            if "__MACOSX" in member or os.path.basename(member).startswith("._"):
                                continue
                            bname = os.path.basename(member)
                            if bname.lower().endswith(EXTENSIONES_IMG):
                                destino = os.path.join(CARPETA_FOTOS_EXTRAIDAS, bname)
                                if not os.path.isfile(destino):
                                    with z.open(member) as src, open(destino, "wb") as dst:
                                        dst.write(src.read())
                except Exception:
                    pass

    fotos = {}
    for raiz, _, archivos in os.walk("."):
        if ".git" in raiz or "__MACOSX" in raiz or ".streamlit" in raiz:
            continue
        for f in sorted(archivos):
            if f.startswith("._"):
                continue
            if f.lower().endswith(EXTENSIONES_IMG):
                fotos[f] = os.path.join(raiz, f)
    return fotos

FOTOS_DISPONIBLES = preparar_fotos_ejercicios()
LISTA_FOTOS_TXT = ", ".join(sorted(FOTOS_DISPONIBLES.keys())) if FOTOS_DISPONIBLES else "Ninguna"

def expandir_sinonimos(texto_norm):
    palabras = texto_norm.split()
    extra = []
    for p in palabras:
        if p in SINONIMOS_BUSQUEDA:
            extra.extend(SINONIMOS_BUSQUEDA[p].split())
    return palabras + extra

def buscar_foto_ejercicio(nombre_ejercicio, foto_archivo="", keyword="", patron=""):
    if not FOTOS_DISPONIBLES:
        return None

    if foto_archivo:
        if foto_archivo in FOTOS_DISPONIBLES:
            return FOTOS_DISPONIBLES[foto_archivo]
        fa_base = os.path.basename(foto_archivo).strip().lower()
        for fname, ruta in FOTOS_DISPONIBLES.items():
            if fname.lower() == fa_base:
                return ruta

    prefijo_esperado = PREFIJOS_PATRON.get(normalizar_texto(patron), "")

    consulta_norm = normalizar_texto(f"{nombre_ejercicio} {keyword} {foto_archivo}")
    tokens_expandidos = [p for p in expandir_sinonimos(consulta_norm) if len(p) >= 2 and p not in STOPWORDS]
    if not tokens_expandidos:
        return None
    raices_q = [raiz_palabra(p) for p in tokens_expandidos]

    candidatos = list(FOTOS_DISPONIBLES.items())
    if prefijo_esperado:
        mismo_grupo = [(f, r) for f, r in candidatos if f.lower().startswith(prefijo_esperado)]
        if mismo_grupo:
            candidatos = mismo_grupo

    mejor_ruta = None
    mejor_score = 0
    for fname, ruta in candidatos:
        if "tabla_resumen" in fname.lower() and "tabla" not in consulta_norm and "resumen" not in consulta_norm:
            continue
        fn_norm = normalizar_texto(os.path.splitext(fname)[0])
        tokens_fn = fn_norm.split()
        score = 0
        vistos = set()
        for p, r in zip(tokens_expandidos, raices_q):
            if p in vistos:
                continue
            vistos.add(p)
            if p in tokens_fn:
                score += 4
            elif len(p) >= 3 and p in fn_norm:
                score += 3
            elif len(r) >= 4 and r in fn_norm:
                score += 2
        if score > mejor_score:
            mejor_score = score
            mejor_ruta = ruta

    return mejor_ruta if mejor_score >= 2 else None

def extraer_fotos_en_texto(texto_respuesta):
    if not FOTOS_DISPONIBLES:
        return []
    encontradas = []
    texto_low = texto_respuesta.lower()
    for fname, ruta in FOTOS_DISPONIBLES.items():
        if fname.lower() in texto_low and ruta not in encontradas:
            encontradas.append(ruta)
    return encontradas[:4]

# ==============================================================================
# 4. CONEXIÓN CON GOOGLE SHEETS (PERSISTENCIA REAL CON FALLBACK LOCAL)
# ==============================================================================
@st.cache_resource
def conectar_google_sheets():
    if not TIENE_GSPREAD:
        return None, "Librería `gspread` no instalada."
    if "gcp_service_account" not in st.secrets or "SHEET_ID" not in st.secrets:
        return None, "Modo local temporal (sin credenciales de Sheets en Secrets)."
    try:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]), scopes=scopes
        )
        cliente = gspread.authorize(creds)
        libro = cliente.open_by_key(st.secrets["SHEET_ID"])

        try:
            ws_hist = libro.worksheet("Historial")
        except gspread.WorksheetNotFound:
            ws_hist = libro.add_worksheet(title="Historial", rows=1000, cols=8)
            ws_hist.append_row([
                "Fecha", "Tipo_Sesion", "Titulo", "Duracion_min",
                "RPE", "Series_Totales", "Notas", "Ejercicios_Resumen"
            ])

        try:
            ws_prog = libro.worksheet("Progresiones")
        except gspread.WorksheetNotFound:
            ws_prog = libro.add_worksheet(title="Progresiones", rows=20, cols=4)
            ws_prog.append_row(["Patron", "Nivel_Actual", "Ejercicio_Actual", "Actualizado"])
            for patron, lista in PROGRESIONES_LIBRO.items():
                ws_prog.append_row([patron, 3, lista[2]["nombre"], date.today().isoformat()])

        return {"historial": ws_hist, "progresiones": ws_prog}, "OK"
    except Exception as e:
        return None, f"Error conectando a Google Sheets: {e}"

SHEETS_CONN, SHEETS_STATUS = conectar_google_sheets()

def cargar_historial():
    if SHEETS_CONN:
        try:
            datos = SHEETS_CONN["historial"].get_all_records()
            return pd.DataFrame(datos)
        except Exception:
            pass
    return pd.DataFrame(st.session_state.get("historial_local", []))

def guardar_sesion_en_historial(registro_dict):
    if SHEETS_CONN:
        try:
            SHEETS_CONN["historial"].append_row([
                registro_dict["Fecha"],
                registro_dict["Tipo_Sesion"],
                registro_dict["Titulo"],
                registro_dict["Duracion_min"],
                registro_dict["RPE"],
                registro_dict["Series_Totales"],
                registro_dict["Notas"],
                registro_dict["Ejercicios_Resumen"]
            ])
            return True, "✅ Sesión guardada permanentemente en Google Sheets."
        except Exception as e:
            return False, f"Error en Sheets ({e}). Guardada en memoria local."
    st.session_state.historial_local.append(registro_dict)
    return True, "✅ Sesión guardada en memoria local (conecta Google Sheets para persistencia permanente)."

def cargar_progresiones():
    defaults = {"Flexiones": 3, "Vertical": 2, "Dominadas": 3, "Sentadillas": 3, "Core": 3}
    if SHEETS_CONN:
        try:
            filas = SHEETS_CONN["progresiones"].get_all_records()
            for f in filas:
                p = f.get("Patron")
                if p in defaults:
                    val = int(f.get("Nivel_Actual", 3))
                    defaults[p] = max(1, min(5, val))
            return defaults
        except Exception:
            pass
    return st.session_state.get("progresiones_local", defaults)

def guardar_progresiones(nuevos_niveles):
    st.session_state.progresiones_local = dict(nuevos_niveles)
    if SHEETS_CONN:
        try:
            ws = SHEETS_CONN["progresiones"]
            ws.clear()
            ws.append_row(["Patron", "Nivel_Actual", "Ejercicio_Actual", "Actualizado"])
            hoy = date.today().isoformat()
            for patron, nivel in nuevos_niveles.items():
                ej = PROGRESIONES_LIBRO[patron][nivel - 1]["nombre"]
                ws.append_row([patron, nivel, ej, hoy])
            return True, "✅ Niveles guardados en Google Sheets."
        except Exception as e:
            return False, f"Error al guardar en Sheets: {e}"
    return True, "✅ Niveles actualizados en memoria local."

# ==============================================================================
# 5. CRONÓMETRO NATIVO HTML/JS RESPONSIVE (100% VISIBLE EN MÓVIL)
# ==============================================================================
def renderizar_cronometro_nativo():
    html_timer = """
    <!DOCTYPE html>
    <html>
    <head>
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
          background: transparent;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
          color: #F8FAFC;
          overflow: hidden;
        }
        #timer-app {
          background: linear-gradient(145deg, #111827 0%, #1E293B 100%);
          border: 1px solid #334155;
          border-radius: 16px;
          padding: 14px;
          box-shadow: 0 6px 20px rgba(0,0,0,0.35);
          width: 100%;
        }
        .header-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 10px;
          gap: 6px;
        }
        .title {
          font-weight: 800;
          font-size: 0.86rem;
          letter-spacing: 0.4px;
          color: #E2E8F0;
        }
        .sound-btn {
          background: #0F172A;
          border: 1px solid #334155;
          color: #CBD5E1;
          border-radius: 8px;
          padding: 4px 8px;
          font-size: 0.76rem;
          cursor: pointer;
        }
        .mode-grid {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 6px;
          margin-bottom: 10px;
        }
        .m-btn {
          background: #0F172A;
          color: #CBD5E1;
          border: 1px solid #334155;
          border-radius: 9px;
          padding: 7px 4px;
          font-size: 0.78rem;
          font-weight: 700;
          cursor: pointer;
          text-align: center;
        }
        .m-btn.active {
          background: #F97316;
          color: #FFFFFF;
          border-color: #F97316;
        }
        .display-box {
          text-align: center;
          padding: 4px 0 8px 0;
        }
        #phase-label {
          font-size: 0.76rem;
          font-weight: 700;
          text-transform: uppercase;
          color: #38BDF8;
          letter-spacing: 1.1px;
        }
        #time-display {
          font-size: 2.9rem;
          font-weight: 800;
          font-variant-numeric: tabular-nums;
          line-height: 1.08;
          margin: 2px 0;
          color: #FFFFFF;
        }
        #round-display {
          font-size: 0.80rem;
          color: #94A3B8;
          min-height: 16px;
        }
        .preset-grid {
          display: grid;
          grid-template-columns: repeat(5, 1fr);
          gap: 5px;
          margin-bottom: 12px;
        }
        .p-btn {
          background: #1E293B;
          color: #E2E8F0;
          border: 1px solid #475569;
          border-radius: 8px;
          padding: 7px 2px;
          font-size: 0.78rem;
          font-weight: 700;
          cursor: pointer;
        }
        .p-btn:active, .p-btn:hover {
          border-color: #F97316;
          color: #FDBA74;
        }
        .inputs-row {
          display: none;
          grid-template-columns: repeat(3, 1fr);
          gap: 6px;
          margin-bottom: 12px;
          font-size: 0.74rem;
          color: #CBD5E1;
          text-align: center;
        }
        .inputs-row.two-col {
          grid-template-columns: repeat(2, 1fr);
        }
        .inputs-row input {
          width: 100%;
          margin-top: 3px;
          background: #0F172A;
          color: #fff;
          border: 1px solid #475569;
          border-radius: 7px;
          padding: 5px 4px;
          text-align: center;
          font-size: 0.86rem;
          font-weight: 700;
        }
        .controls-grid {
          display: grid;
          grid-template-columns: 1.6fr 1fr 0.7fr;
          gap: 8px;
        }
        .ctrl-btn {
          border: none;
          border-radius: 10px;
          padding: 11px 8px;
          font-weight: 700;
          font-size: 0.90rem;
          cursor: pointer;
          color: #FFFFFF;
        }
        #btn-start { background: #F97316; }
        #btn-reset { background: #334155; }
        #btn-plus { background: #1E293B; border: 1px solid #475569; font-size: 0.82rem; }
      </style>
    </head>
    <body>
      <div id="timer-app">
        <div class="header-row">
          <div class="title">⏱️ CRONÓMETRO DE ENTRENO</div>
          <button onclick="toggleSound()" id="btn-sound" class="sound-btn">🔊 Sonido</button>
        </div>

        <div class="mode-grid">
          <button onclick="setMode('rest')" id="btn-mode-rest" class="m-btn active">Descanso</button>
          <button onclick="setMode('tabata')" id="btn-mode-tabata" class="m-btn">Tabata</button>
          <button onclick="setMode('emom')" id="btn-mode-emom" class="m-btn">EMOM</button>
        </div>

        <div class="display-box">
          <div id="phase-label">DESCANSO</div>
          <div id="time-display">01:30</div>
          <div id="round-display"></div>
        </div>

        <div id="presets-rest" class="preset-grid">
          <button onclick="setRest(30)" class="p-btn">30s</button>
          <button onclick="setRest(60)" class="p-btn">60s</button>
          <button onclick="setRest(90)" class="p-btn">90s</button>
          <button onclick="setRest(120)" class="p-btn">2m</button>
          <button onclick="setRest(180)" class="p-btn">3m</button>
        </div>

        <div id="presets-tabata" class="inputs-row">
          <label>Trabajo (s)<input id="t-work" type="number" value="20" min="5" max="120" onchange="resetTimer()"></label>
          <label>Desc. (s)<input id="t-rest" type="number" value="10" min="5" max="120" onchange="resetTimer()"></label>
          <label>Rondas<input id="t-rounds" type="number" value="8" min="1" max="30" onchange="resetTimer()"></label>
        </div>

        <div id="presets-emom" class="inputs-row two-col">
          <label>Intervalo (s)<input id="e-sec" type="number" value="60" min="20" max="180" onchange="resetTimer()"></label>
          <label>Rondas<input id="e-rounds" type="number" value="10" min="1" max="40" onchange="resetTimer()"></label>
        </div>

        <div class="controls-grid">
          <button onclick="startPause()" id="btn-start" class="ctrl-btn">▶ Iniciar</button>
          <button onclick="resetTimer()" id="btn-reset" class="ctrl-btn">↺ Reset</button>
          <button onclick="add15()" id="btn-plus" class="ctrl-btn">+15s</button>
        </div>
      </div>

      <script>
        let mode = 'rest';
        let running = false;
        let soundOn = true;
        let timerId = null;
        let remaining = 90;
        let restSetting = 90;
        let currentRound = 1;
        let totalRounds = 8;
        let isWork = true;
        let audioCtx = null;

        function toggleSound() {
          soundOn = !soundOn;
          document.getElementById('btn-sound').textContent = soundOn ? '🔊 Sonido' : '🔇 Silencio';
        }

        function beep(freq, duration, vol=0.22) {
          if (!soundOn) return;
          try {
            if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.connect(gain);
            gain.connect(audioCtx.destination);
            osc.frequency.value = freq;
            osc.type = 'sine';
            gain.gain.setValueAtTime(vol, audioCtx.currentTime);
            osc.start();
            osc.stop(audioCtx.currentTime + duration);
          } catch(e) {}
        }

        function fmt(sec) {
          const m = String(Math.floor(sec / 60)).padStart(2, '0');
          const s = String(sec % 60).padStart(2, '0');
          return m + ':' + s;
        }

        function updateUI() {
          document.getElementById('time-display').textContent = fmt(Math.max(0, remaining));
          const label = document.getElementById('phase-label');
          const rDisp = document.getElementById('round-display');
          if (mode === 'rest') {
            label.textContent = running ? 'DESCANSO EN CURSO' : 'DESCANSO';
            label.style.color = '#38BDF8';
            rDisp.textContent = '';
          } else if (mode === 'tabata') {
            label.textContent = isWork ? '🔥 ¡TRABAJO!' : '😮‍💨 DESCANSO';
            label.style.color = isWork ? '#10B981' : '#F59E0B';
            rDisp.textContent = 'Ronda ' + currentRound + ' de ' + totalRounds;
          } else {
            label.textContent = '⚡ EMOM ACTIVO';
            label.style.color = '#A78BFA';
            rDisp.textContent = 'Minuto ' + currentRound + ' de ' + totalRounds;
          }
        }

        function setMode(m) {
          stopTimer();
          mode = m;
          ['rest','tabata','emom'].forEach(k => {
            document.getElementById('btn-mode-' + k).classList.toggle('active', k === m);
            document.getElementById('presets-' + k).style.display = (k === m) ? 'grid' : 'none';
          });
          resetTimer();
        }

        function setRest(sec) {
          stopTimer();
          restSetting = sec;
          remaining = sec;
          updateUI();
          startPause();
        }

        function add15() {
          remaining += 15;
          updateUI();
        }

        function stopTimer() {
          running = false;
          if (timerId) { clearInterval(timerId); timerId = null; }
          document.getElementById('btn-start').textContent = '▶ Iniciar';
          document.getElementById('btn-start').style.background = '#F97316';
        }

        function resetTimer() {
          stopTimer();
          currentRound = 1;
          isWork = true;
          if (mode === 'rest') {
            remaining = restSetting;
          } else if (mode === 'tabata') {
            remaining = parseInt(document.getElementById('t-work').value) || 20;
            totalRounds = parseInt(document.getElementById('t-rounds').value) || 8;
          } else {
            remaining = parseInt(document.getElementById('e-sec').value) || 60;
            totalRounds = parseInt(document.getElementById('e-rounds').value) || 10;
          }
          updateUI();
        }

        function tick() {
          remaining--;
          if (remaining > 0 && remaining <= 3) beep(660, 0.10, 0.16);
          if (remaining <= 0) {
            if (mode === 'rest') {
              beep(980, 0.35, 0.28);
              stopTimer();
              document.getElementById('phase-label').textContent = '✅ ¡A POR LA SIGUIENTE SERIE!';
              document.getElementById('phase-label').style.color = '#10B981';
              document.getElementById('time-display').textContent = '00:00';
              return;
            } else if (mode === 'tabata') {
              const wSec = parseInt(document.getElementById('t-work').value) || 20;
              const rSec = parseInt(document.getElementById('t-rest').value) || 10;
              if (isWork) {
                if (currentRound >= totalRounds) {
                  beep(1046, 0.5, 0.3);
                  stopTimer();
                  document.getElementById('phase-label').textContent = '🏆 ¡TABATA COMPLETADO!';
                  document.getElementById('time-display').textContent = '00:00';
                  return;
                }
                isWork = false;
                remaining = rSec;
                beep(520, 0.25, 0.22);
              } else {
                currentRound++;
                isWork = true;
                remaining = wSec;
                beep(880, 0.25, 0.25);
              }
            } else if (mode === 'emom') {
              if (currentRound >= totalRounds) {
                beep(1046, 0.5, 0.3);
                stopTimer();
                document.getElementById('phase-label').textContent = '🏆 ¡EMOM COMPLETADO!';
                document.getElementById('time-display').textContent = '00:00';
                return;
              }
              currentRound++;
              remaining = parseInt(document.getElementById('e-sec').value) || 60;
              beep(880, 0.28, 0.25);
            }
          }
          updateUI();
        }

        function startPause() {
          if (running) {
            stopTimer();
          } else {
            if (remaining <= 0) resetTimer();
            beep(880, 0.10, 0.16);
            running = true;
            document.getElementById('btn-start').textContent = '⏸ Pausar';
            document.getElementById('btn-start').style.background = '#0284C7';
            updateUI();
            timerId = setInterval(tick, 1000);
          }
        }
        updateUI();
      </script>
    </body>
    </html>
    """
    components.html(html_timer, height=325, scrolling=False)

# ==============================================================================
# 6. MODELO GEMINI CON CATÁLOGO DE FOTOS INYECTADO
# ==============================================================================
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])

INSTRUCCIONES_BASE = """
Actúa como un Entrenador Experto en Calistenia y Entrenamiento con el Peso Corporal, fiel al libro "Desencadenado: tu cuerpo es tu gimnasio" de Marcos Vázquez (Fitness Revolucionario).

REGLA CRÍTICA SOBRE FOTOS DE EJERCICIOS:
Dispones del catálogo exacto de fotos del libro en el repositorio: [__LISTA_FOTOS__].
Los prefijos del catálogo corresponden exactamente a:
- `01_Flexion_`: Empuje horizontal (N1 a N5 + Variantes como Diamante, Espartanas, Fondos en sillas, En T, Palmada, Tríceps).
- `02_Vertical_`: Empuje vertical (N1 a N5 + Hindú, Bombardero).
- `03_Dominada_`: Tirón (N1 a N5 + Variantes horizontales en puerta, barra/escoba, bajo mesa, manos juntas).
- `04_Sentadilla_`: Pierna (N1 a N5 + Variantes como Búlgara, etc.).
- `05_Core_`: Core y abdominales (N1 a N5 + Planchas, Bird-Dog, Pies a manos, Bandera/Dragon Flag, Rueda abdominal).
- `06_Completo_`: Cuerpo completo / Metabólico (Burpees, Escaladores, Jumping Jacks...).
- `07_`: Handstand / Pino.

- Cuando generes rutinas o sustituciones en JSON, rellena SIEMPRE `"foto_archivo"` con el nombre EXACTO del archivo de la lista anterior (nunca inventes nombres).
- Cuando respondas en el Coach IA hablando de ejercicios, escribe entre paréntesis el nombre exacto del archivo `.jpg` de la lista para que la app muestre la foto automáticamente.

PRINCIPIOS DEL MÉTODO DESENCADENADO:
1. Trabaja los 5 patrones oficiales (Flexiones, Vertical, Dominadas, Sentadillas y Core) con sus 5 niveles oficiales N1-N5 y variantes.
2. Sobrecarga progresiva por palanca, tempo controlado, pausas isométricas, descansos o densidad (EMOM / Tabata / Circuitos).
3. Respeto articular: calentamiento de 3-5 min y adaptación inmediata ante molestias.
4. Tono directo, claro y práctico en español de España.
"""

INSTRUCCIONES_DESENCADENADO = INSTRUCCIONES_BASE.replace("__LISTA_FOTOS__", LISTA_FOTOS_TXT)

modelo = genai.GenerativeModel(
    model_name="gemini-flash-lite-latest",
    system_instruction=INSTRUCCIONES_DESENCADENADO
)

# ==============================================================================
# 7. ESTADO DE SESIÓN Y SINCRONIZACIÓN AUTOMÁTICA DE NIVELES ENTRE PESTAÑAS
# ==============================================================================
if "historial_local" not in st.session_state:
    st.session_state.historial_local = []
if "progresiones_local" not in st.session_state:
    st.session_state.progresiones_local = cargar_progresiones()
if "rutina_actual" not in st.session_state:
    st.session_state.rutina_actual = None
if "checklist_series" not in st.session_state:
    st.session_state.checklist_series = {}
if "reps_reales" not in st.session_state:
    st.session_state.reps_reales = {}
if "chat_desencadenado" not in st.session_state:
    st.session_state.chat_desencadenado = []

def aplicar_preajuste_general():
    etiqueta = st.session_state.get("sel_nivel_general")
    nivel_fijo = NIVELES_PREAJUSTE.get(etiqueta)
    if nivel_fijo is not None:
        for p in PROGRESIONES_LIBRO.keys():
            st.session_state.progresiones_local[p] = nivel_fijo
            st.session_state[f"hoy_niv_{p}"] = nivel_fijo
            st.session_state[f"slider_prog_{p}"] = nivel_fijo

def sincronizar_desde_hoy(patron):
    nuevo = int(st.session_state[f"hoy_niv_{patron}"])
    st.session_state.progresiones_local[patron] = nuevo
    st.session_state[f"slider_prog_{patron}"] = nuevo
    st.session_state["sel_nivel_general"] = "Personalizado (elegir por patrón)"

def sincronizar_desde_progreso(patron):
    nuevo = int(st.session_state[f"slider_prog_{patron}"])
    st.session_state.progresiones_local[patron] = nuevo
    st.session_state[f"hoy_niv_{patron}"] = nuevo
    st.session_state["sel_nivel_general"] = "Personalizado (elegir por patrón)"

def crear_rutina_rapida_fullbody():
    niv = st.session_state.progresiones_local
    fl = PROGRESIONES_LIBRO["Flexiones"][niv["Flexiones"] - 1]
    ve = PROGRESIONES_LIBRO["Vertical"][niv["Vertical"] - 1]
    do = PROGRESIONES_LIBRO["Dominadas"][niv["Dominadas"] - 1]
    se = PROGRESIONES_LIBRO["Sentadillas"][niv["Sentadillas"] - 1]
    co = PROGRESIONES_LIBRO["Core"][niv["Core"] - 1]
    return {
        "titulo": "Full Body Desencadenado (Tus 5 Patrones)",
        "resumen": "Sesión directa con tu nivel oficial N1–N5 en Flexiones, Vertical, Dominadas, Sentadillas y Core.",
        "tipo_sesion": "Fuerza Full Body",
        "duracion_estimada": 35,
        "id_sesion": datetime.now().strftime("%H%M%S"),
        "calentamiento": [
            "Movilidad articular de muñecas, hombros y cadera (90s)",
            "10 retracciones escapulares + 10 sentadillas suaves al aire",
            "1 serie suave de aproximación del primer ejercicio"
        ],
        "ejercicios": [
            {
                "nombre": fl["nombre"], "patron": "Flexiones", "series": 4,
                "reps_o_tiempo": "6-12 reps", "descanso_seg": 90,
                "clave_tecnica": "Codos a ~45° del torso, glúteo y abdomen bloqueados como una tabla.",
                "foto_archivo": fl["foto"], "foto_keyword": fl["nombre"]
            },
            {
                "nombre": do["nombre"], "patron": "Dominadas", "series": 4,
                "reps_o_tiempo": "5-10 reps", "descanso_seg": 120,
                "clave_tecnica": "Inicia deprimiendo escápulas; baja controlado en 2-3 segundos.",
                "foto_archivo": do["foto"], "foto_keyword": do["nombre"]
            },
            {
                "nombre": se["nombre"], "patron": "Sentadillas", "series": 4,
                "reps_o_tiempo": "8-12 reps", "descanso_seg": 90,
                "clave_tecnica": "Rodilla alineada con el pie, pecho erguido y profundidad controlada.",
                "foto_archivo": se["foto"], "foto_keyword": se["nombre"]
            },
            {
                "nombre": ve["nombre"], "patron": "Vertical", "series": 3,
                "reps_o_tiempo": "5-8 reps / 30s", "descanso_seg": 90,
                "clave_tecnica": "Empuje activo con hombros lejos de las orejas y core firme.",
                "foto_archivo": ve["foto"], "foto_keyword": ve["nombre"]
            },
            {
                "nombre": co["nombre"], "patron": "Core", "series": 3,
                "reps_o_tiempo": "8-12 reps", "descanso_seg": 60,
                "clave_tecnica": "Controla el descenso sin balanceo y mantén la lumbar protegida.",
                "foto_archivo": co["foto"], "foto_keyword": co["nombre"]
            }
        ],
        "vuelta_calma": [
            "Colgado pasivo en barra o estiramiento de pectoral en pared (45s)",
            "Estiramiento de flexores de cadera y respiración nasal profunda (60s)"
        ]
    }

def sustituir_ejercicio_con_ia(idx_ej):
    rutina = st.session_state.rutina_actual
    ej_actual = rutina["ejercicios"][idx_ej]
    otros = [e.get("nombre", "") for i, e in enumerate(rutina["ejercicios"]) if i != idx_ej]
    prompt_sub = f"""
Sustituye este ejercicio de una rutina de "Desencadenado":
- Ejercicio actual a cambiar: {ej_actual.get('nombre')} (Patrón: {ej_actual.get('patron')})
- Ya están en la rutina (NO repetir): {', '.join(otros)}
- Catálogo exacto de fotos disponibles: [{LISTA_FOTOS_TXT}]

Propón UNA alternativa o variante del mismo patrón del libro Desencadenado y devuelve SOLO este JSON:
{{
  "nombre": "Nuevo ejercicio",
  "patron": "{ej_actual.get('patron', 'Flexiones')}",
  "series": {ej_actual.get('series', 3)},
  "reps_o_tiempo": "{ej_actual.get('reps_o_tiempo', '8-10 reps')}",
  "descanso_seg": {ej_actual.get('descanso_seg', 90)},
  "clave_tecnica": "1 consejo técnico preciso",
  "foto_archivo": "NOMBRE_EXACTO_DEL_ARCHIVO.jpg",
  "foto_keyword": "palabra clave"
}}
"""
    resp = modelo.generate_content(prompt_sub)
    match = re.search(r"\{.*\}", resp.text, re.DOTALL)
    if match:
        nuevo_ej = json.loads(match.group(0))
        st.session_state.rutina_actual["ejercicios"][idx_ej] = nuevo_ej
        st.session_state.checklist_series[f"ej_{idx_ej}"] = [False] * int(nuevo_ej.get("series", 3))

# ==============================================================================
# 8. FRAGMENTO INTERACTIVO DE TARJETAS
# ==============================================================================
@st.fragment
def renderizar_tarjetas_rutina():
    rutina = st.session_state.rutina_actual
    if not rutina:
        return

    c_tit, c_tog = st.columns([2.2, 1.0])
    with c_tit:
        st.markdown(f"### 🎯 {rutina.get('titulo', 'Sesión Desencadenado')}")
    with c_tog:
        mostrar_fotos_cards = st.toggle("🖼️ Fotos", value=True, key="toggle_fotos_cards")

    if rutina.get("resumen"):
        st.caption(rutina["resumen"])

    if rutina.get("calentamiento"):
        with st.expander("🔥 Calentamiento (3-5 min)", expanded=False):
            for paso in rutina["calentamiento"]:
                st.markdown(f"- {paso}")

    ejercicios = rutina.get("ejercicios", [])
    series_plan_total = 0
    usa_pills = hasattr(st, "pills")

    for idx, ej in enumerate(ejercicios):
        num_series = int(ej.get("series", 3))
        series_plan_total += num_series
        ej_key = f"ej_{idx}"
        if ej_key not in st.session_state.checklist_series or len(st.session_state.checklist_series[ej_key]) != num_series:
            st.session_state.checklist_series[ej_key] = [False] * num_series

        estados = st.session_state.checklist_series[ej_key]
        completado_ej = all(estados)
        clase_extra = " exercise-card-done" if completado_ej else ""

        nombre = ej.get("nombre", f"Ejercicio {idx+1}")
        patron = ej.get("patron", "General")
        reps = ej.get("reps_o_tiempo", "8-12 reps")
        descanso = ej.get("descanso_seg", 90)
        clave = ej.get("clave_tecnica", "Control total en bajada y abdomen firme.")
        ruta_foto = buscar_foto_ejercicio(
            nombre,
            foto_archivo=ej.get("foto_archivo", ""),
            keyword=ej.get("foto_keyword", ""),
            patron=patron
        )

        if ruta_foto and mostrar_fotos_cards:
            col_info, col_img = st.columns([1.8, 1.0])
        else:
            col_info, col_img = st.container(), None

        with col_info:
            st.markdown(
                f"""
                <div class="exercise-card{clase_extra}">
                  <div class="exercise-title">{'✅ ' if completado_ej else ''}{idx+1}. {nombre}</div>
                  <div class="badge-row">
                    <span class="pill pill-accent">{patron}</span>
                    <span class="pill">🔁 {num_series} × {reps}</span>
                    <span class="pill">⏱️ {descanso}s</span>
                  </div>
                  <div class="cue-box">💡 <strong>Técnica:</strong> {clave}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            opciones_series = [f"S{s+1}" for s in range(num_series)]
            pre_sel = [f"S{s+1}" for s, v in enumerate(estados) if v]
            if usa_pills:
                marcadas = st.pills(
                    "Series completadas",
                    options=opciones_series,
                    default=pre_sel,
                    selection_mode="multi",
                    label_visibility="collapsed",
                    key=f"pills_{idx}_{rutina.get('id_sesion', '0')}_{nombre}"
                )
                st.session_state.checklist_series[ej_key] = [(f"S{s+1}" in marcadas) for s in range(num_series)]
            else:
                cols_s = st.columns(min(num_series, 5))
                for s_i in range(num_series):
                    with cols_s[s_i % 5]:
                        m = st.checkbox(f"S{s_i+1}", value=estados[s_i], key=f"chk_{idx}_{s_i}_{rutina.get('id_sesion', '0')}")
                        st.session_state.checklist_series[ej_key][s_i] = m

            c_rep, c_sub = st.columns([2.2, 1.0])
            with c_rep:
                st.session_state.reps_reales[ej_key] = st.text_input(
                    "Marca real",
                    value=st.session_state.reps_reales.get(ej_key, ""),
                    placeholder="Reps/seg reales (ej: 8-8-7-6)",
                    label_visibility="collapsed",
                    key=f"rep_in_{idx}_{rutina.get('id_sesion', '0')}_{nombre}"
                )
            with c_sub:
                if st.button("🔄 Cambiar", key=f"swap_{idx}_{rutina.get('id_sesion', '0')}", use_container_width=True):
                    with st.spinner("Buscando alternativa..."):
                        try:
                            sustituir_ejercicio_con_ia(idx)
                            st.rerun(scope="fragment")
                        except Exception as e:
                            st.error(f"Error cambiando ejercicio: {e}")

        if col_img is not None and ruta_foto:
            with col_img:
                st.image(ruta_foto, caption=os.path.basename(ruta_foto), use_container_width=True)

        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

    series_hechas_vivo = sum(sum(st.session_state.checklist_series.get(f"ej_{i}", [])) for i in range(len(ejercicios)))
    progreso = (series_hechas_vivo / series_plan_total) if series_plan_total > 0 else 0.0
    st.progress(progreso, text=f"Progreso: {series_hechas_vivo} / {series_plan_total} series ({int(progreso*100)}%)")

    if rutina.get("vuelta_calma"):
        with st.expander("🧘 Vuelta a la calma", expanded=False):
            for paso in rutina["vuelta_calma"]:
                st.markdown(f"- {paso}")

    st.markdown("---")
    st.markdown("#### 💾 Guardar Sesión")
    c_dur, c_rpe = st.columns(2)
    with c_dur:
        dur_real = st.number_input("Duración (min)", 5, 120, int(rutina.get("duracion_estimada", 30)), step=5)
    with c_rpe:
        rpe_real = st.slider("Esfuerzo (RPE 1-10)", 1, 10, 7)
    notas_fin = st.text_input("Sensaciones hoy", placeholder="Ej: Buena energía, hombro sin molestia")

    if st.button("💾 Guardar Entreno en Historial", type="primary", use_container_width=True):
        partes_ej = []
        for i, e in enumerate(ejercicios):
            hechas = sum(st.session_state.checklist_series.get(f"ej_{i}", []))
            marca = st.session_state.reps_reales.get(f"ej_{i}", "").strip()
            detalle = marca if marca else e.get("reps_o_tiempo", "")
            partes_ej.append(f"{e.get('nombre')} ({hechas}/{e.get('series', 3)} · {detalle})")

        registro = {
            "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Tipo_Sesion": rutina.get("tipo_sesion", "Fuerza"),
            "Titulo": rutina.get("titulo", "Entreno Desencadenado"),
            "Duracion_min": int(dur_real),
            "RPE": int(rpe_real),
            "Series_Totales": int(series_hechas_vivo),
            "Notas": notas_fin,
            "Ejercicios_Resumen": " | ".join(partes_ej)
        }
        ok, msg = guardar_sesion_en_historial(registro)
        if ok:
            st.success(msg)
        else:
            st.warning(msg)

# ==============================================================================
# 9. CABECERA Y NAVEGACIÓN DE 4 PESTAÑAS CORTAS
# ==============================================================================
col_head, col_stat = st.columns([2.5, 1.2])
with col_head:
    st.title("🔥 Desencadenado")
with col_stat:
    estado_txt = "🟢 Sheets OK" if SHEETS_CONN else "🟡 Local"
    st.caption(f"{estado_txt} · 📸 {len(FOTOS_DISPONIBLES)} fotos")

tab_entreno, tab_progreso, tab_galeria, tab_coach = st.tabs([
    "🏋️ Hoy",
    "📈 Progreso",
    "📸 Fotos",
    "🤖 Coach"
])

# ==============================================================================
# PESTAÑA 1: ENTRENO DE HOY (CON SELECTOR DE NIVEL INTEGRADO)
# ==============================================================================
with tab_entreno:
    expandir_config = st.session_state.rutina_actual is None

    with st.expander("⚙️ Configurar / Generar nueva rutina", expanded=expandir_config):
        c1, c2 = st.columns(2)
        with c1:
            tipo_sesion = st.selectbox(
                "Formato",
                [
                    "Fuerza Full Body",
                    "Empuje (Flexiones + Vertical) + Core",
                    "Tirón (Dominadas) + Sentadillas",
                    "Circuito Metabólico (06_Completo)",
                    "Tabata / HIIT Express",
                    "Movilidad y Handstand"
                ]
            )
            duracion = st.slider("Tiempo (min)", 10, 60, 30, step=5)
        with c2:
            energia = st.select_slider(
                "Energía hoy",
                options=["Baja", "Media", "Alta", "A tope"],
                value="Alta"
            )
            material = st.multiselect(
                "Material",
                ["Solo suelo", "Barra dominadas", "Sillas / Mesa", "Balón / Rueda", "Bandas"],
                default=["Solo suelo", "Barra dominadas"]
            )

        # ---- SELECTOR DE NIVEL DIRECTAMENTE EN LA CONFIGURACIÓN DE RUTINA ----
        st.markdown("##### 🎯 Nivel actual (N1–N5 de *Desencadenado*)")
        st.selectbox(
            "Preajuste rápido de nivel",
            list(NIVELES_PREAJUSTE.keys()),
            key="sel_nivel_general",
            on_change=aplicar_preajuste_general,
            help="Elige un nivel global N1–N5 para ajustar todos los patrones a la vez, o afina cada patrón individualmente abajo."
        )

        cols_niv = st.columns(5)
        for idx_p, (patron, lista_ej) in enumerate(PROGRESIONES_LIBRO.items()):
            niv_act = int(st.session_state.progresiones_local.get(patron, 3))
            if f"hoy_niv_{patron}" not in st.session_state:
                st.session_state[f"hoy_niv_{patron}"] = niv_act
            with cols_niv[idx_p]:
                st.selectbox(
                    patron,
                    options=[1, 2, 3, 4, 5],
                    format_func=lambda n, l=lista_ej: f"N{n} · {l[n-1]['nombre'].split('. ', 1)[1]}",
                    key=f"hoy_niv_{patron}",
                    on_change=sincronizar_desde_hoy,
                    args=(patron,)
                )

        molestias = st.text_input(
            "Molestia o foco hoy",
            placeholder="Ej: Hombro cargado, foco en dominadas y core..."
        )

        b_ia, b_rap = st.columns([1.4, 1.0])
        with b_ia:
            lanzar_ia = st.button("⚡ Generar con IA", type="primary", use_container_width=True)
        with b_rap:
            lanzar_rapida = st.button("🚀 Full Body Directo", use_container_width=True)

        if lanzar_rapida:
            st.session_state.rutina_actual = crear_rutina_rapida_fullbody()
            st.session_state.checklist_series = {}
            st.session_state.reps_reales = {}
            st.rerun()

        if lanzar_ia:
            df_hist = cargar_historial()
            ultimos_str = "Sin entrenos previos."
            if not df_hist.empty:
                ultimos = df_hist.tail(5)
                ultimos_str = "\n".join([
                    f"- {r.get('Fecha', '')}: {r.get('Titulo', '')} (RPE {r.get('RPE', '')}) -> {r.get('Ejercicios_Resumen', '')}"
                    for _, r in ultimos.iterrows()
                ])

            niveles_str = "\n".join([
                f"- {p}: Nivel {n}/5 ({PROGRESIONES_LIBRO[p][n-1]['nombre']} -> {PROGRESIONES_LIBRO[p][n-1]['foto']})"
                for p, n in st.session_state.progresiones_local.items()
            ])

            prompt_rutina = f"""
Diseña una sesión siguiendo "Desencadenado: tu cuerpo es tu gimnasio" (Marcos Vázquez).

NIVELES DEL ATLETA (escala oficial N1-N5 del libro):
{niveles_str}

ÚLTIMOS ENTRENOS:
{ultimos_str}

HOY:
- Formato: {tipo_sesion} | Tiempo: {duracion} min | Energía: {energia}
- Material: {', '.join(material) if material else 'Solo suelo'}
- Molestias / foco: {molestias if molestias else 'Ninguna'}

FOTOS DISPONIBLES (elige el nombre EXACTO para "foto_archivo"):
[{LISTA_FOTOS_TXT}]

Devuelve ÚNICAMENTE un JSON válido con esta estructura:
{{
  "titulo": "Título breve y concreto",
  "resumen": "Objetivo de hoy en 1 frase",
  "duracion_estimada": {duracion},
  "calentamiento": ["Paso 1", "Paso 2", "Paso 3"],
  "ejercicios": [
    {{
      "nombre": "Nombre del ejercicio",
      "patron": "Flexiones | Vertical | Dominadas | Sentadillas | Core | Completo",
      "series": 4,
      "reps_o_tiempo": "6-8 reps",
      "descanso_seg": 90,
      "clave_tecnica": "1 pista técnica clave",
      "foto_archivo": "NOMBRE_EXACTO.jpg",
      "foto_keyword": "palabra clave"
    }}
  ],
  "vuelta_calma": ["Estiramiento 1", "Estiramiento 2"]
}}
Incluye entre 4 y 6 ejercicios ajustados a {duracion} min.
"""
            with st.spinner("Diseñando tu rutina..."):
                try:
                    resp = modelo.generate_content(prompt_rutina)
                    match = re.search(r"\{.*\}", resp.text, re.DOTALL)
                    if match:
                        rutina_json = json.loads(match.group(0))
                        rutina_json["tipo_sesion"] = tipo_sesion
                        rutina_json["id_sesion"] = datetime.now().strftime("%H%M%S")
                        st.session_state.rutina_actual = rutina_json
                        st.session_state.checklist_series = {}
                        st.session_state.reps_reales = {}
                        st.rerun()
                    else:
                        st.error("Formato inesperado de la IA. Inténtalo de nuevo.")
                except Exception as e:
                    st.error(f"Error al generar la rutina: {e}")

    renderizar_cronometro_nativo()

    if st.session_state.rutina_actual:
        st.markdown("---")
        renderizar_tarjetas_rutina()
    else:
        st.info("👆 Elige tu nivel arriba y pulsa **⚡ Generar con IA** o **🚀 Full Body Directo** para cargar tus tarjetas con fotos y checklist.")

# ==============================================================================
# PESTAÑA 2: PROGRESIONES OFICIALES (N1-N5 SINCRONIZADAS) Y ESTADÍSTICAS
# ==============================================================================
with tab_progreso:
    df_hist = cargar_historial()

    entrenos_semana = 0
    if not df_hist.empty and "Fecha" in df_hist.columns:
        hace_7 = (date.today() - timedelta(days=6)).isoformat()
        fechas_str = df_hist["Fecha"].astype(str).str.slice(0, 10)
        entrenos_semana = int((fechas_str >= hace_7).sum())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Últimos 7 días", f"{entrenos_semana} / 3")
    k2.metric("Sesiones totales", len(df_hist))
    min_tot = int(pd.to_numeric(df_hist["Duracion_min"], errors="coerce").fillna(0).sum()) if not df_hist.empty else 0
    k3.metric("Minutos", f"{min_tot} min")
    ser_tot = int(pd.to_numeric(df_hist["Series_Totales"], errors="coerce").fillna(0).sum()) if not df_hist.empty else 0
    k4.metric("Series totales", ser_tot)

    st.markdown("---")
    col_niveles, col_radar = st.columns([1.3, 1.0])

    with col_niveles:
        st.markdown("#### 🎯 Tus 5 Progresiones Oficiales (N1–N5)")
        nuevos_niveles = {}
        for patron, lista_ej in PROGRESIONES_LIBRO.items():
            nivel_prev = int(st.session_state.progresiones_local.get(patron, 3))
            if f"slider_prog_{patron}" not in st.session_state:
                st.session_state[f"slider_prog_{patron}"] = nivel_prev
            nivel_sel = st.slider(
                f"{patron} (N{nivel_prev}/5)",
                min_value=1, max_value=5,
                key=f"slider_prog_{patron}",
                on_change=sincronizar_desde_progreso,
                args=(patron,)
            )
            nuevos_niveles[patron] = nivel_sel
            item_act = lista_ej[nivel_sel - 1]
            sig = f" → *Reto: {lista_ej[nivel_sel]['nombre']}*" if nivel_sel < 5 else " 🏆 *¡Nivel 5 dominado!*"
            st.caption(f"**{item_act['nombre']}**{sig}")

        if st.button("💾 Guardar Niveles en Sheets", type="primary", use_container_width=True):
            ok, msg = guardar_progresiones(nuevos_niveles)
            st.success(msg) if ok else st.warning(msg)

    with col_radar:
        st.markdown("#### 🕸️ Equilibrio (Escala N1–N5)")
        patrones_rad = list(nuevos_niveles.keys())
        valores_rad = list(nuevos_niveles.values())
        fig_radar = go.Figure()
        fig_radar.add_trace(go.Scatterpolar(
            r=valores_rad + [valores_rad[0]],
            theta=patrones_rad + [patrones_rad[0]],
            fill="toself",
            fillcolor="rgba(249, 115, 22, 0.28)",
            line=dict(color="#F97316", width=3)
        ))
        fig_radar.update_layout(
            polar=dict(
                bgcolor="#161B22",
                radialaxis=dict(visible=True, range=[0, 5], dtick=1, gridcolor="#334155", tickfont=dict(color="#94A3B8")),
                angularaxis=dict(gridcolor="#334155", tickfont=dict(color="#F8FAFC", size=12))
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=35, r=35, t=20, b=20),
            height=320,
            showlegend=False
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    with st.expander("🖼️ Ver las 5 fotos de tus niveles actuales", expanded=False):
        cols_prev = st.columns(5)
        for i_p, (patron, nivel) in enumerate(nuevos_niveles.items()):
            item = PROGRESIONES_LIBRO[patron][nivel - 1]
            ruta = buscar_foto_ejercicio(item["nombre"], foto_archivo=item["foto"], patron=patron)
            with cols_prev[i_p]:
                if ruta:
                    st.image(ruta, caption=f"{patron}: N{nivel}", use_container_width=True)
                else:
                    st.caption(f"{patron}: falta `{item['foto']}`")

    st.markdown("---")
    st.markdown("#### 📊 Historial")
    if not df_hist.empty:
        df_plot = df_hist.copy()
        df_plot["Fecha_corta"] = df_plot["Fecha"].astype(str).str.slice(0, 10)
        df_plot["Series_Totales"] = pd.to_numeric(df_plot["Series_Totales"], errors="coerce").fillna(0)
        fig_bar = px.bar(
            df_plot.tail(14),
            x="Fecha_corta",
            y="Series_Totales",
            color="Tipo_Sesion",
            title="Series por sesión",
            template="plotly_dark"
        )
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#161B22", height=280)
        st.plotly_chart(fig_bar, use_container_width=True)
        st.dataframe(df_hist.iloc[::-1], use_container_width=True, hide_index=True)

        csv_backup = df_hist.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Descargar CSV", csv_backup, "historial_desencadenado.csv", "text/csv")
    else:
        st.info("Guarda tu primera sesión en la pestaña **🏋️ Hoy** para ver tus gráficas aquí.")

# ==============================================================================
# PESTAÑA 3: GALERÍA VISUAL POR CATEGORÍAS DEL LIBRO
# ==============================================================================
with tab_galeria:
    st.subheader(f"📸 Galería Técnica ({len(FOTOS_DISPONIBLES)} fotos)")
    if FOTOS_DISPONIBLES:
        c_cat, c_busq = st.columns([1.1, 1.4])
        with c_cat:
            cat_gal = st.selectbox(
                "Categoría",
                [
                    "Todas",
                    "01_Flexion (Empuje)",
                    "02_Vertical (Hombro/Pino)",
                    "03_Dominada (Tirón)",
                    "04_Sentadilla (Pierna)",
                    "05_Core (Abdomen)",
                    "06_Completo (Metabólico)",
                    "07_Handstand",
                    "08_Tablas / Programa"
                ]
            )
        with c_busq:
            busq_gal = st.text_input("Buscar por palabra:", placeholder="Ej: diamante, bulgara, plancha, tabla...")

        nombres_gal = sorted(FOTOS_DISPONIBLES.keys())
        if cat_gal != "Todas":
            pref = cat_gal.split(" ")[0].lower()
            nombres_gal = [n for n in nombres_gal if n.lower().startswith(pref[:3])]
        if busq_gal:
            bn = normalizar_texto(busq_gal)
            nombres_gal = [n for n in nombres_gal if bn in normalizar_texto(n)]

        if not nombres_gal:
            st.warning("No hay fotos que coincidan con ese filtro.")
        else:
            st.caption(f"Mostrando {min(len(nombres_gal), 30)} de {len(nombres_gal)} imágenes.")
            cols_gal = st.columns(3)
            for idx_g, fname in enumerate(nombres_gal[:30]):
                with cols_gal[idx_g % 3]:
                    st.image(FOTOS_DISPONIBLES[fname], caption=os.path.splitext(fname)[0], use_container_width=True)
    else:
        st.warning("No se encontraron imágenes (`.jpg`, `.png`, `.zip`) en tu repositorio de GitHub.")

# ==============================================================================
# PESTAÑA 4: COACH IA CONECTADO AL HISTORIAL, PROGRESIONES Y FOTOS
# ==============================================================================
with tab_coach:
    st.subheader("🤖 Coach IA Desencadenado")
    st.caption("Conoce tus niveles N1–N5, tus últimos entrenos y tus fotos del libro.")

    for msg in st.session_state.chat_desencadenado:
        with st.chat_message(msg["rol"]):
            st.markdown(msg["texto"])
            if msg["rol"] == "assistant" and msg.get("fotos"):
                cols_f = st.columns(min(len(msg["fotos"]), 2))
                for i_f, r_f in enumerate(msg["fotos"]):
                    with cols_f[i_f % 2]:
                        st.image(r_f, caption=os.path.basename(r_f), use_container_width=True)

    pregunta = st.chat_input("Ej: ¿Cómo paso de 01_Flexion_N3_Clasica a N4 o Flexión Diamante?")
    if pregunta:
        st.session_state.chat_desencadenado.append({"rol": "user", "texto": pregunta})
        with st.chat_message("user"):
            st.markdown(pregunta)

        with st.chat_message("assistant"):
            try:
                niveles_ctx = ", ".join([
                    f"{p}: N{n}/5 ({PROGRESIONES_LIBRO[p][n-1]['nombre']})"
                    for p, n in st.session_state.progresiones_local.items()
                ])
                df_h = cargar_historial()
                hist_ctx = "Sin sesiones previas."
                if not df_h.empty:
                    hist_ctx = "; ".join([
                        f"{r.get('Fecha','')}: {r.get('Titulo','')} (RPE {r.get('RPE','')})"
                        for _, r in df_h.tail(4).iterrows()
                    ])

                contexto_vivo = f"[DATOS REALES — Niveles: {niveles_ctx} | Últimos entrenos: {hist_ctx}]\n\nPregunta: {pregunta}"
                historial_api = [
                    {"role": "user" if m["rol"] == "user" else "model", "parts": [m["texto"]]}
                    for m in st.session_state.chat_desencadenado[:-1]
                ]
                chat = modelo.start_chat(history=historial_api)
                resp = chat.send_message(contexto_vivo)
                st.markdown(resp.text)

                fotos_resp = extraer_fotos_en_texto(resp.text)
                if not fotos_resp:
                    foto_fb = buscar_foto_ejercicio(f"{pregunta} {resp.text[:180]}")
                    if foto_fb:
                        fotos_resp = [foto_fb]

                if fotos_resp:
                    cols_f = st.columns(min(len(fotos_resp), 2))
                    for i_f, r_f in enumerate(fotos_resp):
                        with cols_f[i_f % 2]:
                            st.image(r_f, caption=os.path.basename(r_f), use_container_width=True)

                st.session_state.chat_desencadenado.append({
                    "rol": "assistant",
                    "texto": resp.text,
                    "fotos": fotos_resp
                })
            except Exception as e:
                st.error(f"Error de conexión con Gemini: {e}")
