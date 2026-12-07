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
# 1. CONFIGURACIÓN DE PÁGINA Y CSS RESPONSIVE ESTILO APP NATIVA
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

    /* Pestañas compactas en 1 fila en móvil */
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

    /* Desplegables multilínea sin cortes */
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

    /* Banner del Plan Activo + Barra Semanal */
    .plan-banner {
        background: linear-gradient(135deg, #161B22 0%, #1E293B 100%);
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 14px 16px;
        margin-bottom: 12px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
    }
    .plan-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
        margin-bottom: 10px;
    }
    .plan-title {
        font-size: 1.02rem;
        font-weight: 800;
        color: #F8FAFC;
    }
    .plan-sub {
        font-size: 0.80rem;
        color: #94A3B8;
    }
    .plan-badge {
        background: rgba(249, 115, 22, 0.18);
        color: #FDBA74;
        border: 1px solid rgba(249, 115, 22, 0.5);
        border-radius: 999px;
        padding: 3px 10px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    .week-strip {
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 6px;
        margin-top: 6px;
    }
    .day-chip {
        background: #0F172A;
        border: 1px solid #2D3748;
        border-radius: 10px;
        padding: 6px 2px;
        text-align: center;
        font-size: 0.74rem;
        font-weight: 700;
        color: #94A3B8;
    }
    .day-chip.done {
        background: rgba(16, 185, 129, 0.16);
        border-color: #10B981;
        color: #6EE7B7;
    }
    .day-chip.today {
        background: rgba(249, 115, 22, 0.20);
        border-color: #F97316;
        color: #FDBA74;
    }

    /* Tarjetas visuales de ejercicio */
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
    .next-up-bar {
        background: #0F172A;
        border: 1px dashed #334155;
        border-radius: 10px;
        padding: 8px 12px;
        font-size: 0.82rem;
        color: #94A3B8;
        margin-top: 8px;
    }

    /* Tarjetas de Progreso y Resumen Post-Entreno */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin-bottom: 12px;
    }
    .kpi-card {
        background: linear-gradient(145deg, #161B22 0%, #1B2330 100%);
        border: 1px solid #2D3748;
        border-radius: 14px;
        padding: 12px 14px;
    }
    .kpi-label {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #94A3B8;
        font-weight: 700;
    }
    .kpi-val {
        font-size: 1.45rem;
        font-weight: 800;
        color: #F8FAFC;
        margin-top: 2px;
    }
    .kpi-sub {
        font-size: 0.74rem;
        color: #FDBA74;
        margin-top: 2px;
    }

    /* Calendario mapa de calor 28 días */
    .cal-grid {
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 6px;
        margin-top: 8px;
    }
    .cal-head {
        text-align: center;
        font-size: 0.72rem;
        color: #94A3B8;
        font-weight: 700;
        padding-bottom: 2px;
    }
    .cal-cell {
        border-radius: 9px;
        padding: 8px 4px;
        text-align: center;
        font-size: 0.76rem;
        font-weight: 700;
        border: 1px solid #2D3748;
        background: #0F172A;
        color: #64748B;
    }
    .cal-cell.lvl1 {
        background: rgba(16, 185, 129, 0.22);
        border-color: #10B981;
        color: #A7F3D0;
    }
    .cal-cell.lvl2 {
        background: rgba(249, 115, 22, 0.25);
        border-color: #F97316;
        color: #FED7AA;
    }
    .cal-cell.lvl3 {
        background: rgba(239, 68, 68, 0.28);
        border-color: #EF4444;
        color: #FECACA;
    }
    .cal-cell.is-today {
        box-shadow: 0 0 0 2px #38BDF8 inset;
    }

    /* Resumen post-entreno */
    .summary-card {
        background: linear-gradient(135deg, #10241E 0%, #162B24 100%);
        border: 1px solid #10B981;
        border-radius: 14px;
        padding: 16px;
        margin: 12px 0;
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
        .kpi-grid {
            grid-template-columns: repeat(2, 1fr);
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

# ==============================================================================
# 3. CATÁLOGO DE PLANES / RETOS DE 21-28 DÍAS
# ==============================================================================
PLANES_DESENCADENADO = {
    "Plan Base Desencadenado (28 días)": {
        "duracion_dias": 28,
        "meta_semanal": 4,
        "descripcion": "Alterna Fuerza Full Body (N1–N5), Empuje+Core, Tirón+Pierna y Metabólico.",
        "ciclo_semanal": [
            {"tipo": "fullbody", "etiqueta": "Fuerza Full Body (5 Patrones)"},
            {"tipo": "descanso", "etiqueta": "Descanso activo / Movilidad"},
            {"tipo": "empuje_core", "etiqueta": "Empuje (Flexión + Vertical) + Core"},
            {"tipo": "tiron_pierna", "etiqueta": "Tirón (Dominadas) + Sentadillas"},
            {"tipo": "descanso", "etiqueta": "Descanso activo / Paseo"},
            {"tipo": "metabolico", "etiqueta": "Circuito Metabólico Desencadenado"},
            {"tipo": "descanso", "etiqueta": "Recuperación completa"},
        ]
    },
    "Reto 21 Días — Desbloquea tus Dominadas": {
        "duracion_dias": 21,
        "meta_semanal": 4,
        "descripcion": "Enfoque específico en tirón (03_Dominada), agarre, remos horizontales y escápula.",
        "ciclo_semanal": [
            {"tipo": "foco_dominadas", "etiqueta": "Fuerza Dominadas + Remos Horizontales"},
            {"tipo": "empuje_core", "etiqueta": "Compensación Empuje + Core"},
            {"tipo": "descanso", "etiqueta": "Descanso de agarre y antebrazos"},
            {"tipo": "foco_dominadas", "etiqueta": "Volumen Tirón + Negativas / Escápula"},
            {"tipo": "descanso", "etiqueta": "Recuperación activa"},
            {"tipo": "fullbody", "etiqueta": "Full Body con prioridad Tirón"},
            {"tipo": "descanso", "etiqueta": "Descanso completo"},
        ]
    },
    "Reto 21 Días — Core de Acero": {
        "duracion_dias": 21,
        "meta_semanal": 4,
        "descripcion": "Progresión estructurada de 05_Core (suelo, barra, planchas, Bird-Dog y rueda).",
        "ciclo_semanal": [
            {"tipo": "foco_core", "etiqueta": "Core Fuerza (Progresión N + Planchas)"},
            {"tipo": "fullbody", "etiqueta": "Full Body Desencadenado"},
            {"tipo": "descanso", "etiqueta": "Descanso / Movilidad"},
            {"tipo": "foco_core", "etiqueta": "Core Anti-Extensión y Rotación"},
            {"tipo": "tiron_pierna", "etiqueta": "Tirón + Sentadillas"},
            {"tipo": "descanso", "etiqueta": "Recuperación activa"},
            {"tipo": "descanso", "etiqueta": "Descanso completo"},
        ]
    },
    "Reto 28 Días — Vertical y Pino (Handstand)": {
        "duracion_dias": 28,
        "meta_semanal": 4,
        "descripcion": "Fuerza de hombro vertical (02_Vertical), línea corporal y práctica técnica de pino.",
        "ciclo_semanal": [
            {"tipo": "foco_vertical", "etiqueta": "Empuje Vertical + Línea de Pino"},
            {"tipo": "tiron_pierna", "etiqueta": "Compensación Tirón + Pierna"},
            {"tipo": "descanso", "etiqueta": "Descanso de muñecas y hombros"},
            {"tipo": "foco_vertical", "etiqueta": "Técnica Handstand + Core"},
            {"tipo": "descanso", "etiqueta": "Movilidad torácica"},
            {"tipo": "fullbody", "etiqueta": "Full Body Desencadenado"},
            {"tipo": "descanso", "etiqueta": "Descanso completo"},
        ]
    }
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
# 4. BIBLIOTECA AUTOMÁTICA DE FOTOS Y EMPAREJAMIENTO EXACTO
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
# 5. CONEXIÓN CON GOOGLE SHEETS (HISTORIAL + PROGRESIONES + PLAN_ACTIVO)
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

        # Pestaña 1: Historial (con soporte retrocompatible para columna Recuperacion)
        try:
            ws_hist = libro.worksheet("Historial")
            cabecera = ws_hist.row_values(1)
            if cabecera and "Recuperacion" not in cabecera:
                ws_hist.update_cell(1, len(cabecera) + 1, "Recuperacion")
        except gspread.WorksheetNotFound:
            ws_hist = libro.add_worksheet(title="Historial", rows=1000, cols=10)
            ws_hist.append_row([
                "Fecha", "Tipo_Sesion", "Titulo", "Duracion_min",
                "RPE", "Series_Totales", "Notas", "Ejercicios_Resumen", "Recuperacion"
            ])

        # Pestaña 2: Progresiones
        try:
            ws_prog = libro.worksheet("Progresiones")
        except gspread.WorksheetNotFound:
            ws_prog = libro.add_worksheet(title="Progresiones", rows=20, cols=4)
            ws_prog.append_row(["Patron", "Nivel_Actual", "Ejercicio_Actual", "Actualizado"])
            for patron, lista in PROGRESIONES_LIBRO.items():
                ws_prog.append_row([patron, 3, lista[2]["nombre"], date.today().isoformat()])

        # Pestaña 3: Plan_Activo
        try:
            ws_plan = libro.worksheet("Plan_Activo")
        except gspread.WorksheetNotFound:
            ws_plan = libro.add_worksheet(title="Plan_Activo", rows=10, cols=5)
            ws_plan.append_row(["Plan_Nombre", "Fecha_Inicio", "Dia_Actual", "Dias_Completados_JSON", "Actualizado"])
            ws_plan.append_row([
                "Plan Base Desencadenado (28 días)",
                date.today().isoformat(),
                1,
                "[]",
                date.today().isoformat()
            ])

        return {"historial": ws_hist, "progresiones": ws_prog, "plan": ws_plan}, "OK"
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
                registro_dict["Ejercicios_Resumen"],
                registro_dict.get("Recuperacion", "Normal")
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

def cargar_plan_activo():
    default_plan = {
        "Plan_Nombre": "Plan Base Desencadenado (28 días)",
        "Fecha_Inicio": date.today().isoformat(),
        "Dia_Actual": 1,
        "Dias_Completados": []
    }
    if SHEETS_CONN and "plan" in SHEETS_CONN:
        try:
            filas = SHEETS_CONN["plan"].get_all_records()
            if filas:
                f = filas[0]
                nombre = f.get("Plan_Nombre", default_plan["Plan_Nombre"])
                if nombre not in PLANES_DESENCADENADO:
                    nombre = default_plan["Plan_Nombre"]
                dias_comp = json.loads(str(f.get("Dias_Completados_JSON", "[]") or "[]"))
                return {
                    "Plan_Nombre": nombre,
                    "Fecha_Inicio": str(f.get("Fecha_Inicio", date.today().isoformat())),
                    "Dia_Actual": max(1, int(f.get("Dia_Actual", 1))),
                    "Dias_Completados": sorted(list(set(int(x) for x in dias_comp)))
                }
        except Exception:
            pass
    return st.session_state.get("plan_local", default_plan)

def guardar_plan_activo(plan_dict):
    st.session_state.plan_local = dict(plan_dict)
    if SHEETS_CONN and "plan" in SHEETS_CONN:
        try:
            ws = SHEETS_CONN["plan"]
            ws.clear()
            ws.append_row(["Plan_Nombre", "Fecha_Inicio", "Dia_Actual", "Dias_Completados_JSON", "Actualizado"])
            ws.append_row([
                plan_dict["Plan_Nombre"],
                plan_dict["Fecha_Inicio"],
                int(plan_dict["Dia_Actual"]),
                json.dumps(plan_dict["Dias_Completados"]),
                date.today().isoformat()
            ])
            return True
        except Exception:
            return False
    return True

# ==============================================================================
# 6. CRONÓMETRO NATIVO HTML/JS CON GUÍA POR VOZ (WEB SPEECH API es-ES)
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
          font-size: 0.85rem;
          letter-spacing: 0.4px;
          color: #E2E8F0;
        }
        .sound-btn {
          background: #0F172A;
          border: 1px solid #334155;
          color: #FDBA74;
          border-radius: 8px;
          padding: 5px 9px;
          font-size: 0.76rem;
          font-weight: 700;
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
          <div class="title">⏱️ CRONÓMETRO GUIADO</div>
          <button onclick="cycleAudioMode()" id="btn-sound" class="sound-btn">🗣️ Voz</button>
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
        // audioMode: 'voice' | 'beep' | 'mute'
        let audioMode = 'voice';
        let timerId = null;
        let remaining = 90;
        let restSetting = 90;
        let currentRound = 1;
        let totalRounds = 8;
        let isWork = true;
        let audioCtx = null;

        function cycleAudioMode() {
          const btn = document.getElementById('btn-sound');
          if (audioMode === 'voice') {
            audioMode = 'beep';
            btn.textContent = '🔔 Pitido';
            btn.style.color = '#38BDF8';
          } else if (audioMode === 'beep') {
            audioMode = 'mute';
            btn.textContent = '🔇 Silencio';
            btn.style.color = '#94A3B8';
          } else {
            audioMode = 'voice';
            btn.textContent = '🗣️ Voz';
            btn.style.color = '#FDBA74';
            speak('Voz activada');
          }
        }

        function speak(texto) {
          if (audioMode !== 'voice') return;
          try {
            if ('speechSynthesis' in window) {
              window.speechSynthesis.cancel();
              const u = new SpeechSynthesisUtterance(texto);
              u.lang = 'es-ES';
              u.rate = 1.06;
              window.speechSynthesis.speak(u);
            }
          } catch(e) {}
        }

        function beep(freq, duration, vol=0.22) {
          if (audioMode === 'mute') return;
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
          if (remaining > 0 && remaining <= 3) {
            if (audioMode === 'voice') speak(String(remaining));
            else beep(660, 0.10, 0.16);
          }
          if (remaining <= 0) {
            if (mode === 'rest') {
              beep(980, 0.30, 0.25);
              speak('Descanso terminado, a por la siguiente serie');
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
                  beep(1046, 0.45, 0.3);
                  speak('Tabata completado, gran trabajo');
                  stopTimer();
                  document.getElementById('phase-label').textContent = '🏆 ¡TABATA COMPLETADO!';
                  document.getElementById('time-display').textContent = '00:00';
                  return;
                }
                isWork = false;
                remaining = rSec;
                beep(520, 0.22, 0.22);
                speak('Descansa ' + rSec + ' segundos');
              } else {
                currentRound++;
                isWork = true;
                remaining = wSec;
                beep(880, 0.22, 0.25);
                speak('Ronda ' + currentRound + ', trabaja');
              }
            } else if (mode === 'emom') {
              if (currentRound >= totalRounds) {
                beep(1046, 0.45, 0.3);
                speak('Emom completado, enhorabuena');
                stopTimer();
                document.getElementById('phase-label').textContent = '🏆 ¡EMOM COMPLETADO!';
                document.getElementById('time-display').textContent = '00:00';
                return;
              }
              currentRound++;
              remaining = parseInt(document.getElementById('e-sec').value) || 60;
              beep(880, 0.25, 0.25);
              speak('Minuto ' + currentRound + ', vamos');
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
            if (mode === 'tabata' && currentRound === 1 && isWork) speak('Empezamos, trabaja');
            else if (mode === 'emom' && currentRound === 1) speak('Minuto uno, vamos');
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
    components.html(html_timer, height=330, scrolling=False)

# ==============================================================================
# 7. MODELO GEMINI CON CATÁLOGO DE FOTOS INYECTADO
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
3. Respeto articular: calentamiento de 3-5 min y adaptación inmediata ante molestias (Hombros, Muñecas, Rodillas, Lumbar).
4. Tono directo, claro y práctico en español de España.
"""

INSTRUCCIONES_DESENCADENADO = INSTRUCCIONES_BASE.replace("__LISTA_FOTOS__", LISTA_FOTOS_TXT)

modelo = genai.GenerativeModel(
    model_name="gemini-flash-lite-latest",
    system_instruction=INSTRUCCIONES_DESENCADENADO
)

# ==============================================================================
# 8. ESTADO DE SESIÓN Y GENERADORES DE RUTINAS AUTO-REGULADAS (CHECK-IN + PLAN)
# ==============================================================================
if "historial_local" not in st.session_state:
    st.session_state.historial_local = []
if "progresiones_local" not in st.session_state:
    st.session_state.progresiones_local = cargar_progresiones()
if "plan_local" not in st.session_state:
    st.session_state.plan_local = cargar_plan_activo()
if "rutina_actual" not in st.session_state:
    st.session_state.rutina_actual = None
if "checklist_series" not in st.session_state:
    st.session_state.checklist_series = {}
if "reps_reales" not in st.session_state:
    st.session_state.reps_reales = {}
if "chat_desencadenado" not in st.session_state:
    st.session_state.chat_desencadenado = []
if "idx_guiado" not in st.session_state:
    st.session_state.idx_guiado = 0
if "ultimo_resumen_guardado" not in st.session_state:
    st.session_state.ultimo_resumen_guardado = None
if "checkin_sueno" not in st.session_state:
    st.session_state.checkin_sueno = "🙂 Normal"
if "checkin_molestias" not in st.session_state:
    st.session_state.checkin_molestias = []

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

def aplicar_autoregulacion_checkin(ejercicios, sueno, articulaciones):
    ajustados = []
    ajuste_volumen = -1 if "Justo" in str(sueno) else 0
    extra_descanso = 30 if "Justo" in str(sueno) else 0
    mol = set(articulaciones or [])

    for ej in ejercicios:
        e = dict(ej)
        patron = e.get("patron", "")
        e["series"] = max(2, int(e.get("series", 3)) + ajuste_volumen)
        e["descanso_seg"] = int(e.get("descanso_seg", 90)) + extra_descanso

        # Adaptaciones articulares inteligentes
        if "Muñecas" in mol and patron in ("Flexiones", "Vertical"):
            if patron == "Flexiones":
                e["nombre"] = "Fondos entre sillas (muñeca neutra)"
                e["foto_archivo"] = "01_Flexion_Var_Fondos_Dips_2_Sillas.jpg"
                e["clave_tecnica"] = "Agarre neutro para proteger muñecas; hombros abajo y pecho firme."
            else:
                e["clave_tecnica"] = "Usa puños cerrados o agarres neutros y evita hiperextensión de muñeca."
        if "Hombros" in mol and patron == "Vertical":
            e["nombre"] = "Flexión manos elevadas controlada (cuidado hombro)"
            e["patron"] = "Flexiones"
            e["foto_archivo"] = "01_Flexion_N1_Manos_Elevadas_Mesa.jpg"
            e["clave_tecnica"] = "Codos a ~35° del torso, recorrido sin dolor y retracción escapular."
        if "Rodillas" in mol and patron == "Sentadillas":
            e["nombre"] = "Media sentadilla controlada con apoyo (cuidado rodilla)"
            e["foto_archivo"] = "04_Sentadilla_N1_Media_Con_Apoyo_Silla.jpg"
            e["clave_tecnica"] = "Baja solo hasta rango libre de dolor; empuja desde el talón y glúteo."
        if "Lumbar" in mol and patron == "Core":
            e["nombre"] = "Plancha isométrica / Bird-Dog (protección lumbar)"
            e["foto_archivo"] = "05_Core_Var_Plancha_Isometrica.jpg"
            e["reps_o_tiempo"] = "30-40s"
            e["clave_tecnica"] = "Columna neutra, abdomen en tensión sin arquear la zona baja."

        ajustados.append(e)
    return ajustados

def construir_rutina_directa(tipo_codigo, sueno="🙂 Normal", articulaciones=None, dia_plan=None):
    niv = st.session_state.progresiones_local
    articulaciones = articulaciones or []
    fl = PROGRESIONES_LIBRO["Flexiones"][niv["Flexiones"] - 1]
    ve = PROGRESIONES_LIBRO["Vertical"][niv["Vertical"] - 1]
    do = PROGRESIONES_LIBRO["Dominadas"][niv["Dominadas"] - 1]
    se = PROGRESIONES_LIBRO["Sentadillas"][niv["Sentadillas"] - 1]
    co = PROGRESIONES_LIBRO["Core"][niv["Core"] - 1]

    if tipo_codigo == "rescate":
        fl_r = PROGRESIONES_LIBRO["Flexiones"][max(0, niv["Flexiones"] - 2)]
        se_r = PROGRESIONES_LIBRO["Sentadillas"][max(0, niv["Sentadillas"] - 2)]
        ej_base = [
            {
                "nombre": f"Suave: {se_r['nombre']}", "patron": "Sentadillas", "series": 2,
                "reps_o_tiempo": "10 reps fluidas", "descanso_seg": 45,
                "clave_tecnica": "Ritmo cómodo para lubricar caderas y rodillas sin fatiga.",
                "foto_archivo": se_r["foto"], "foto_keyword": se_r["nombre"], "es_progresion_objetivo": False
            },
            {
                "nombre": f"Suave: {fl_r['nombre']}", "patron": "Flexiones", "series": 2,
                "reps_o_tiempo": "8-10 reps", "descanso_seg": 45,
                "clave_tecnica": "Deja 3-4 reps en recámara; hoy el objetivo es mantener la racha.",
                "foto_archivo": fl_r["foto"], "foto_keyword": fl_r["nombre"], "es_progresion_objetivo": False
            },
            {
                "nombre": "Plancha isométrica o Bird-Dog", "patron": "Core", "series": 2,
                "reps_o_tiempo": "30 seg", "descanso_seg": 45,
                "clave_tecnica": "Respiración nasal lenta y abdomen firme.",
                "foto_archivo": "05_Core_Var_Plancha_Isometrica.jpg", "foto_keyword": "plancha", "es_progresion_objetivo": False
            }
        ]
        return {
            "titulo": "🛟 Rescate de Racha Express (7 min)",
            "resumen": "Micro-sesión sin material para mantener el hábito activo en días complicados.",
            "tipo_sesion": "Rescate 7 min",
            "duracion_estimada": 7,
            "dia_plan": dia_plan,
            "id_sesion": datetime.now().strftime("%H%M%S"),
            "calentamiento": ["60s de movilidad suave de hombros, muñecas y cadera"],
            "ejercicios": aplicar_autoregulacion_checkin(ej_base, "🙂 Normal", articulaciones),
            "vuelta_calma": ["30s de respiración profunda y estiramiento de espalda"]
        }

    if tipo_codigo == "empuje_core":
        titulo = "Empuje + Core Desencadenado"
        resumen = "Fuerza de empuje horizontal y vertical combinada con estabilidad de core."
        tipo_txt = "Empuje + Core"
        dur = 30
        ej_base = [
            {"nombre": fl["nombre"], "patron": "Flexiones", "series": 4, "reps_o_tiempo": "6-12 reps", "descanso_seg": 90, "clave_tecnica": "Codos a ~45°, pecho hasta rozar el suelo y bloquea arriba.", "foto_archivo": fl["foto"], "foto_keyword": fl["nombre"], "es_progresion_objetivo": True},
            {"nombre": ve["nombre"], "patron": "Vertical", "series": 4, "reps_o_tiempo": "5-8 reps / 30s", "descanso_seg": 105, "clave_tecnica": "Empuje activo con hombros lejos de las orejas.", "foto_archivo": ve["foto"], "foto_keyword": ve["nombre"], "es_progresion_objetivo": True},
            {"nombre": "Flexión diamante / manos juntas", "patron": "Flexiones", "series": 3, "reps_o_tiempo": "6-10 reps", "descanso_seg": 75, "clave_tecnica": "Foco en tríceps y control en el descenso.", "foto_archivo": "01_Flexion_Var_Manos_Juntas_Diamante.jpg", "foto_keyword": "diamante", "es_progresion_objetivo": False},
            {"nombre": co["nombre"], "patron": "Core", "series": 4, "reps_o_tiempo": "8-12 reps", "descanso_seg": 60, "clave_tecnica": "Sube controlado y frena el descenso sin balanceo.", "foto_archivo": co["foto"], "foto_keyword": co["nombre"], "es_progresion_objetivo": True},
        ]
    elif tipo_codigo == "tiron_pierna":
        titulo = "Tirón + Pierna Desencadenado"
        resumen = "Dominadas, remos horizontales y fuerza unilateral de piernas."
        tipo_txt = "Tirón + Pierna"
        dur = 35
        ej_base = [
            {"nombre": do["nombre"], "patron": "Dominadas", "series": 4, "reps_o_tiempo": "5-10 reps", "descanso_seg": 120, "clave_tecnica": "Deprime escápulas antes de doblar codos; baja en 2-3s.", "foto_archivo": do["foto"], "foto_keyword": do["nombre"], "es_progresion_objetivo": True},
            {"nombre": se["nombre"], "patron": "Sentadillas", "series": 4, "reps_o_tiempo": "8-12 reps", "descanso_seg": 90, "clave_tecnica": "Rodilla alineada con el pie, torso estable.", "foto_archivo": se["foto"], "foto_keyword": se["nombre"], "es_progresion_objetivo": True},
            {"nombre": "Dominada horizontal (barra / escoba / mesa)", "patron": "Dominadas", "series": 3, "reps_o_tiempo": "8-12 reps", "descanso_seg": 75, "clave_tecnica": "Cuerpo en tabla y lleva el pecho hacia la barra.", "foto_archivo": "03_Dominada_Var_Horizontal_Barra_Y_Escoba_Sillas.jpg", "foto_keyword": "horizontal", "es_progresion_objetivo": False},
            {"nombre": "Sentadilla búlgara", "patron": "Sentadillas", "series": 3, "reps_o_tiempo": "8-10 reps/lado", "descanso_seg": 75, "clave_tecnica": "Empeine trasero apoyado suave, foco en glúteo y cuádriceps.", "foto_archivo": "04_Sentadilla_Var_Sentadilla_Bulgara.jpg", "foto_keyword": "bulgara", "es_progresion_objetivo": False},
        ]
    elif tipo_codigo == "foco_dominadas":
        titulo = "Especial Dominadas y Tirón"
        resumen = "Construye fuerza de tracción vertical, horizontal y control escapular."
        tipo_txt = "Reto Dominadas"
        dur = 30
        ej_base = [
            {"nombre": do["nombre"], "patron": "Dominadas", "series": 5, "reps_o_tiempo": "4-8 reps", "descanso_seg": 120, "clave_tecnica": "Calidad máxima en cada rep; para 1-2 antes del fallo.", "foto_archivo": do["foto"], "foto_keyword": do["nombre"], "es_progresion_objetivo": True},
            {"nombre": "Dominada horizontal (barra / escoba)", "patron": "Dominadas", "series": 4, "reps_o_tiempo": "8-12 reps", "descanso_seg": 90, "clave_tecnica": "Pausa de 1 segundo arriba juntando escápulas.", "foto_archivo": "03_Dominada_Var_Horizontal_Barra_Y_Escoba_Sillas.jpg", "foto_keyword": "horizontal", "es_progresion_objetivo": False},
            {"nombre": "Colgado activo y retracción escapular", "patron": "Dominadas", "series": 3, "reps_o_tiempo": "25-35s", "descanso_seg": 60, "clave_tecnica": "Hombros alejados de las orejas y abdomen firme.", "foto_archivo": "03_Dominada_N1_Colgarse_Activo_Y_Flexionado.jpg", "foto_keyword": "colgarse", "es_progresion_objetivo": False},
            {"nombre": co["nombre"], "patron": "Core", "series": 3, "reps_o_tiempo": "8-10 reps", "descanso_seg": 60, "clave_tecnica": "Evita balancearte en la barra.", "foto_archivo": co["foto"], "foto_keyword": co["nombre"], "es_progresion_objetivo": True},
        ]
    elif tipo_codigo == "foco_core":
        titulo = "Especial Core de Acero"
        resumen = "Fuerza de flexión, anti-extensión y estabilidad lateral de tronco."
        tipo_txt = "Reto Core"
        dur = 25
        ej_base = [
            {"nombre": co["nombre"], "patron": "Core", "series": 4, "reps_o_tiempo": "8-12 reps", "descanso_seg": 75, "clave_tecnica": "Control absoluto en la fase excéntrica.", "foto_archivo": co["foto"], "foto_keyword": co["nombre"], "es_progresion_objetivo": True},
            {"nombre": "Plancha isométrica estricta", "patron": "Core", "series": 3, "reps_o_tiempo": "40-60s", "descanso_seg": 60, "clave_tecnica": "Aprieta glúteos y empuja el suelo con los antebrazos.", "foto_archivo": "05_Core_Var_Plancha_Isometrica.jpg", "foto_keyword": "plancha", "es_progresion_objetivo": False},
            {"nombre": "Plancha lateral", "patron": "Core", "series": 3, "reps_o_tiempo": "30s/lado", "descanso_seg": 45, "clave_tecnica": "Cadera alta y línea recta de hombro a tobillo.", "foto_archivo": "05_Core_Var_Plancha_Lateral.jpg", "foto_keyword": "plancha lateral", "es_progresion_objetivo": False},
            {"nombre": "Bird-Dog (extensión cruzada)", "patron": "Core", "series": 3, "reps_o_tiempo": "8 reps/lado", "descanso_seg": 45, "clave_tecnica": "Pausa de 2s en extensión sin girar la pelvis.", "foto_archivo": "05_Core_Var_Flexion_SM_Bird_Dog.jpg", "foto_keyword": "bird dog", "es_progresion_objetivo": False},
        ]
    elif tipo_codigo == "foco_vertical":
        titulo = "Especial Empuje Vertical y Pino"
        resumen = "Fuerza de hombros en plano vertical y equilibrio corporal."
        tipo_txt = "Reto Vertical"
        dur = 30
        ej_base = [
            {"nombre": ve["nombre"], "patron": "Vertical", "series": 4, "reps_o_tiempo": "5-8 reps / 30s", "descanso_seg": 105, "clave_tecnica": "Empuja fuerte contra el suelo y bloquea codos arriba.", "foto_archivo": ve["foto"], "foto_keyword": ve["nombre"], "es_progresion_objetivo": True},
            {"nombre": "Pino contra pared (estabilidad)", "patron": "Vertical", "series": 3, "reps_o_tiempo": "25-40s", "descanso_seg": 90, "clave_tecnica": "Presiona el suelo con las yemas de los dedos y abdomen en hollow.", "foto_archivo": "02_Vertical_N2_Sobre_Manos_Pino_Pared.jpg", "foto_keyword": "pino pared", "es_progresion_objetivo": False},
            {"nombre": fl["nombre"], "patron": "Flexiones", "series": 3, "reps_o_tiempo": "8-10 reps", "descanso_seg": 75, "clave_tecnica": "Control escapular completo.", "foto_archivo": fl["foto"], "foto_keyword": fl["nombre"], "es_progresion_objetivo": True},
            {"nombre": co["nombre"], "patron": "Core", "series": 3, "reps_o_tiempo": "8-12 reps", "descanso_seg": 60, "clave_tecnica": "Esencial para mantener la línea recta en el pino.", "foto_archivo": co["foto"], "foto_keyword": co["nombre"], "es_progresion_objetivo": True},
        ]
    elif tipo_codigo == "metabolico":
        titulo = "Circuito Metabólico Desencadenado"
        resumen = "Alta densidad cardiovascular combinando cuerpo completo y core (usa modo Tabata o EMOM)."
        tipo_txt = "Metabólico"
        dur = 20
        ej_base = [
            {"nombre": se["nombre"], "patron": "Sentadillas", "series": 4, "reps_o_tiempo": "12-15 reps", "descanso_seg": 45, "clave_tecnica": "Ritmo ágil manteniendo profundidad y rodillas estables.", "foto_archivo": se["foto"], "foto_keyword": se["nombre"], "es_progresion_objetivo": False},
            {"nombre": fl["nombre"], "patron": "Flexiones", "series": 4, "reps_o_tiempo": "10-12 reps", "descanso_seg": 45, "clave_tecnica": "Técnica limpia sin hundir la cadera bajo fatiga.", "foto_archivo": fl["foto"], "foto_keyword": fl["nombre"], "es_progresion_objetivo": False},
            {"nombre": "Burpees / Escaladores (Cuerpo Completo)", "patron": "Completo", "series": 4, "reps_o_tiempo": "30-40s", "descanso_seg": 45, "clave_tecnica": "Respira con ritmo constante y apoya firme las manos.", "foto_archivo": "", "foto_keyword": "burpee escalador", "es_progresion_objetivo": False},
            {"nombre": "Plancha isométrica", "patron": "Core", "series": 3, "reps_o_tiempo": "40s", "descanso_seg": 45, "clave_tecnica": "Controla las pulsaciones respirando por la nariz.", "foto_archivo": "05_Core_Var_Plancha_Isometrica.jpg", "foto_keyword": "plancha", "es_progresion_objetivo": False},
        ]
    else:  # fullbody
        titulo = "Full Body Desencadenado (5 Patrones)"
        resumen = "Sesión completa con tus niveles oficiales N1–N5 en los 5 patrones del libro."
        tipo_txt = "Fuerza Full Body"
        dur = 35
        ej_base = [
            {"nombre": fl["nombre"], "patron": "Flexiones", "series": 4, "reps_o_tiempo": "6-12 reps", "descanso_seg": 90, "clave_tecnica": "Codos a ~45° del torso, glúteo y abdomen bloqueados como una tabla.", "foto_archivo": fl["foto"], "foto_keyword": fl["nombre"], "es_progresion_objetivo": True},
            {"nombre": do["nombre"], "patron": "Dominadas", "series": 4, "reps_o_tiempo": "5-10 reps", "descanso_seg": 120, "clave_tecnica": "Inicia deprimiendo escápulas; baja controlado en 2-3 segundos.", "foto_archivo": do["foto"], "foto_keyword": do["nombre"], "es_progresion_objetivo": True},
            {"nombre": se["nombre"], "patron": "Sentadillas", "series": 4, "reps_o_tiempo": "8-12 reps", "descanso_seg": 90, "clave_tecnica": "Rodilla alineada con el pie, pecho erguido y profundidad controlada.", "foto_archivo": se["foto"], "foto_keyword": se["nombre"], "es_progresion_objetivo": True},
            {"nombre": ve["nombre"], "patron": "Vertical", "series": 3, "reps_o_tiempo": "5-8 reps / 30s", "descanso_seg": 90, "clave_tecnica": "Empuje activo con hombros lejos de las orejas y core firme.", "foto_archivo": ve["foto"], "foto_keyword": ve["nombre"], "es_progresion_objetivo": True},
            {"nombre": co["nombre"], "patron": "Core", "series": 3, "reps_o_tiempo": "8-12 reps", "descanso_seg": 60, "clave_tecnica": "Controla el descenso sin balanceo y mantén la lumbar protegida.", "foto_archivo": co["foto"], "foto_keyword": co["nombre"], "es_progresion_objetivo": True},
        ]

    if "Justo" in str(sueno):
        resumen += " (Auto-regulada: -1 serie y +30s descanso por recuperación justa)."
    if articulaciones:
        resumen += f" (Protección activa: {', '.join(articulaciones)})."

    return {
        "titulo": f"Día {dia_plan} · {titulo}" if dia_plan else titulo,
        "resumen": resumen,
        "tipo_sesion": tipo_txt,
        "duracion_estimada": dur,
        "dia_plan": dia_plan,
        "id_sesion": datetime.now().strftime("%H%M%S"),
        "calentamiento": [
            "Movilidad articular de muñecas, hombros y cadera (90s)",
            "10 retracciones escapulares + 10 sentadillas suaves al aire",
            "1 serie suave de aproximación del primer ejercicio"
        ],
        "ejercicios": aplicar_autoregulacion_checkin(ej_base, sueno, articulaciones),
        "vuelta_calma": [
            "Colgado pasivo en barra o estiramiento de pectoral en pared (45s)",
            "Estiramiento de flexores de cadera y respiración nasal profunda (60s)"
        ]
    }

def sustituir_ejercicio_con_ia(idx_ej):
    rutina = st.session_state.rutina_actual
    ej_actual = rutina["ejercicios"][idx_ej]
    otros = [e.get("nombre", "") for i, e in enumerate(rutina["ejercicios"]) if i != idx_ej]
    mol = st.session_state.get("checkin_molestias", [])
    prompt_sub = f"""
Sustituye este ejercicio de una rutina de "Desencadenado":
- Ejercicio actual a cambiar: {ej_actual.get('nombre')} (Patrón: {ej_actual.get('patron')})
- Ya están en la rutina (NO repetir): {', '.join(otros)}
- Molestias articulares a respetar: {', '.join(mol) if mol else 'Ninguna'}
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
  "foto_keyword": "palabra clave",
  "es_progresion_objetivo": false
}}
"""
    resp = modelo.generate_content(prompt_sub)
    match = re.search(r"\{.*\}", resp.text, re.DOTALL)
    if match:
        nuevo_ej = json.loads(match.group(0))
        st.session_state.rutina_actual["ejercicios"][idx_ej] = nuevo_ej
        st.session_state.checklist_series[f"ej_{idx_ej}"] = [False] * int(nuevo_ej.get("series", 3))

# ==============================================================================
# 9. CÁLCULO DE RACHAS Y CALENDARIO DE CONSISTENCIA (28 DÍAS)
# ==============================================================================
def calcular_metricas_adherencia(df_hist, meta_semanal=3):
    fechas_map = {}
    if not df_hist.empty and "Fecha" in df_hist.columns:
        for _, row in df_hist.iterrows():
            f_str = str(row.get("Fecha", ""))[:10]
            try:
                datetime.strptime(f_str, "%Y-%m-%d")
            except Exception:
                continue
            rpe_v = pd.to_numeric(row.get("RPE", 6), errors="coerce")
            rpe_v = int(rpe_v) if pd.notna(rpe_v) else 6
            fechas_map[f_str] = max(fechas_map.get(f_str, 0), rpe_v)

    hoy = date.today()
    entrenos_7d = sum(1 for d_i in range(7) if (hoy - timedelta(days=d_i)).isoformat() in fechas_map)

    lunes_actual = hoy - timedelta(days=hoy.weekday())
    semanas_racha = 0
    for w in range(0, 52):
        ini_sem = lunes_actual - timedelta(days=7 * w)
        cnt = sum(1 for d_i in range(7) if (ini_sem + timedelta(days=d_i)).isoformat() in fechas_map)
        if w == 0:
            if cnt >= meta_semanal:
                semanas_racha += 1
            elif cnt == 0:
                continue
        else:
            if cnt >= meta_semanal:
                semanas_racha += 1
            else:
                break

    semana_estados = []
    letras = ["L", "M", "X", "J", "V", "S", "D"]
    for i in range(7):
        d = lunes_actual + timedelta(days=i)
        d_iso = d.isoformat()
        if d_iso in fechas_map:
            est = "done"
        elif d == hoy:
            est = "today"
        else:
            est = "pending"
        semana_estados.append((letras[i], d.day, est))

    return fechas_map, entrenos_7d, semanas_racha, semana_estados

def renderizar_calendario_28_dias(fechas_map):
    hoy = date.today()
    lunes_actual = hoy - timedelta(days=hoy.weekday())
    inicio_grid = lunes_actual - timedelta(days=21)

    celdas = "".join([f"<div class='cal-head'>{d}</div>" for d in ["L", "M", "X", "J", "V", "S", "D"]])
    for i in range(28):
        d = inicio_grid + timedelta(days=i)
        d_iso = d.isoformat()
        rpe = fechas_map.get(d_iso, 0)
        clases = ["cal-cell"]
        if rpe >= 8:
            clases.append("lvl3")
        elif rpe >= 5:
            clases.append("lvl2")
        elif rpe > 0:
            clases.append("lvl1")
        if d == hoy:
            clases.append("is-today")
        etiqueta = f"{d.day}" + (" 🔥" if rpe > 0 else "")
        celdas += f"<div class='{' '.join(clases)}' title='{d_iso} (RPE {rpe})'>{etiqueta}</div>"

    st.markdown(f"<div class='cal-grid'>{celdas}</div>", unsafe_allow_html=True)
    st.caption("🟩 Suave / Rescate (RPE 1–4) · 🟧 Fuerza (RPE 5–7) · 🟥 Alta intensidad (RPE 8–10) · 🔵 Borde azul = Hoy")

# ==============================================================================
# 10. FRAGMENTO INTERACTIVO DE TARJETAS (VISTA LISTA + MODO GUIADO 1-A-1)
# ==============================================================================
def _renderizar_una_tarjeta(ej, idx, id_sesion, mostrar_fotos_cards, usa_pills, num_total_ej):
    num_series = int(ej.get("series", 3))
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
        col_info, col_img = st.columns([1.75, 1.0])
    else:
        col_info, col_img = st.container(), None

    with col_info:
        st.markdown(
            f"""
            <div class="exercise-card{clase_extra}">
              <div class="exercise-title">{'✅ ' if completado_ej else ''}{idx+1}/{num_total_ej} · {nombre}</div>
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
                key=f"pills_{idx}_{id_sesion}_{nombre}"
            ) or []
            st.session_state.checklist_series[ej_key] = [(f"S{s+1}" in marcadas) for s in range(num_series)]
        else:
            cols_s = st.columns(min(num_series, 5))
            for s_i in range(num_series):
                with cols_s[s_i % 5]:
                    m = st.checkbox(f"S{s_i+1}", value=estados[s_i], key=f"chk_{idx}_{s_i}_{id_sesion}")
                    st.session_state.checklist_series[ej_key][s_i] = m

        c_rep, c_sub = st.columns([2.1, 1.0])
        with c_rep:
            st.session_state.reps_reales[ej_key] = st.text_input(
                "Marca real",
                value=st.session_state.reps_reales.get(ej_key, ""),
                placeholder="Reps/seg reales (ej: 8-8-7-6)",
                label_visibility="collapsed",
                key=f"rep_in_{idx}_{id_sesion}_{nombre}"
            )
        with c_sub:
            if st.button("🔄 Cambiar", key=f"swap_{idx}_{id_sesion}", use_container_width=True):
                with st.spinner("Buscando alternativa..."):
                    try:
                        sustituir_ejercicio_con_ia(idx)
                        st.rerun(scope="fragment")
                    except Exception as e:
                        st.error(f"Error cambiando ejercicio: {e}")

    if col_img is not None and ruta_foto:
        with col_img:
            st.image(ruta_foto, caption=os.path.basename(ruta_foto), use_container_width=True)

@st.fragment
def renderizar_tarjetas_rutina():
    rutina = st.session_state.rutina_actual
    if not rutina:
        return

    st.markdown(f"### 🎯 {rutina.get('titulo', 'Sesión Desencadenado')}")
    if rutina.get("resumen"):
        st.caption(rutina["resumen"])

    # Controles del Workout Player (Guiado 1 a 1 vs Lista + Toggles)
    c_m1, c_m2, c_m3, c_m4 = st.columns([1.4, 0.85, 0.85, 0.85])
    with c_m1:
        modo_vista = st.radio(
            "Modo de entrenamiento",
            ["▶️ Guiado (1 a 1)", "📋 Lista completa"],
            horizontal=True,
            label_visibility="collapsed",
            key="radio_modo_vista"
        )
    with c_m2:
        mostrar_cal = st.toggle("🔥 Calent.", value=True, key="tog_cal")
    with c_m3:
        mostrar_vuelta = st.toggle("🧘 Estir.", value=True, key="tog_vuelta")
    with c_m4:
        mostrar_fotos_cards = st.toggle("🖼️ Fotos", value=True, key="toggle_fotos_cards")

    if mostrar_cal and rutina.get("calentamiento"):
        with st.expander("🔥 Calentamiento y Activación (3-5 min)", expanded=False):
            for paso in rutina["calentamiento"]:
                st.markdown(f"- {paso}")

    ejercicios = rutina.get("ejercicios", [])
    if not ejercicios:
        return

    id_sesion = rutina.get("id_sesion", "0")
    usa_pills = hasattr(st, "pills")
    series_plan_total = sum(int(e.get("series", 3)) for e in ejercicios)

    if "Guiado" in modo_vista:
        idx_act = max(0, min(st.session_state.idx_guiado, len(ejercicios) - 1))
        st.session_state.idx_guiado = idx_act

        _renderizar_una_tarjeta(ejercicios[idx_act], idx_act, id_sesion, mostrar_fotos_cards, usa_pills, len(ejercicios))

        if idx_act < len(ejercicios) - 1:
            sig_ej = ejercicios[idx_act + 1]
            st.markdown(
                f"<div class='next-up-bar'>⏭️ <strong>A continuación:</strong> {sig_ej.get('nombre')} "
                f"({sig_ej.get('series', 3)} × {sig_ej.get('reps_o_tiempo', '')})</div>",
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                "<div class='next-up-bar'>🏁 <strong>Último ejercicio de la sesión.</strong> ¡Remátalo y guarda tu progreso!</div>",
                unsafe_allow_html=True
            )

        b_prev, b_pos, b_next = st.columns([1, 1, 1])
        with b_prev:
            if st.button("⬅️ Anterior", disabled=(idx_act == 0), use_container_width=True, key="btn_guiado_prev"):
                st.session_state.idx_guiado = max(0, idx_act - 1)
                st.rerun(scope="fragment")
        with b_pos:
            st.markdown(
                f"<div style='text-align:center; padding-top:10px; font-weight:700; color:#94A3B8;'>Ejercicio {idx_act+1} de {len(ejercicios)}</div>",
                unsafe_allow_html=True
            )
        with b_next:
            if st.button("Siguiente ➡️", disabled=(idx_act >= len(ejercicios) - 1), use_container_width=True, key="btn_guiado_next"):
                st.session_state.idx_guiado = min(len(ejercicios) - 1, idx_act + 1)
                st.rerun(scope="fragment")
    else:
        for idx, ej in enumerate(ejercicios):
            _renderizar_una_tarjeta(ej, idx, id_sesion, mostrar_fotos_cards, usa_pills, len(ejercicios))
            st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

    series_hechas_vivo = sum(sum(st.session_state.checklist_series.get(f"ej_{i}", [])) for i in range(len(ejercicios)))
    progreso = (series_hechas_vivo / series_plan_total) if series_plan_total > 0 else 0.0
    st.progress(progreso, text=f"Progreso de sesión: {series_hechas_vivo} / {series_plan_total} series ({int(progreso*100)}%)")

    if mostrar_vuelta and rutina.get("vuelta_calma"):
        with st.expander("🧘 Vuelta a la calma", expanded=False):
            for paso in rutina["vuelta_calma"]:
                st.markdown(f"- {paso}")

    st.markdown("---")
    st.markdown("#### 💾 Finalizar y Guardar Sesión")
    c_dur, c_rpe = st.columns(2)
    with c_dur:
        dur_real = st.number_input("Duración (min)", 5, 120, int(rutina.get("duracion_estimada", 30)), step=5)
    with c_rpe:
        rpe_real = st.slider("Esfuerzo (RPE 1-10)", 1, 10, 7)
    notas_fin = st.text_input("Sensaciones hoy", placeholder="Ej: Buena energía, control limpio en la bajada")

    if st.button("💾 Guardar Entreno en Historial", type="primary", use_container_width=True):
        partes_ej = []
        candidatos_subida = []
        for i, e in enumerate(ejercicios):
            total_s = int(e.get("series", 3))
            hechas = sum(st.session_state.checklist_series.get(f"ej_{i}", []))
            marca = st.session_state.reps_reales.get(f"ej_{i}", "").strip()
            detalle = marca if marca else e.get("reps_o_tiempo", "")
            partes_ej.append(f"{e.get('nombre')} ({hechas}/{total_s} · {detalle})")

            # Detector de Auto-Subida de Nivel (100% series + RPE <= 7 + nivel < 5)
            pat = e.get("patron", "")
            if pat in PROGRESIONES_LIBRO and hechas >= total_s and total_s > 0 and rpe_real <= 7:
                niv_act = int(st.session_state.progresiones_local.get(pat, 3))
                if niv_act < 5 and pat not in [c["patron"] for c in candidatos_subida]:
                    candidatos_subida.append({
                        "patron": pat,
                        "nivel_actual": niv_act,
                        "nivel_siguiente": niv_act + 1,
                        "nuevo_nombre": PROGRESIONES_LIBRO[pat][niv_act]["nombre"]
                    })

        sueno_act = st.session_state.get("checkin_sueno", "🙂 Normal")
        mol_act = st.session_state.get("checkin_molestias", [])
        recup_str = f"{sueno_act}" + (f" | Molestias: {', '.join(mol_act)}" if mol_act else "")

        registro = {
            "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Tipo_Sesion": rutina.get("tipo_sesion", "Fuerza"),
            "Titulo": rutina.get("titulo", "Entreno Desencadenado"),
            "Duracion_min": int(dur_real),
            "RPE": int(rpe_real),
            "Series_Totales": int(series_hechas_vivo),
            "Notas": notas_fin,
            "Ejercicios_Resumen": " | ".join(partes_ej),
            "Recuperacion": recup_str
        }
        ok, msg = guardar_sesion_en_historial(registro)

        # Marcar día del plan como completado y avanzar automáticamente
        dia_p = rutina.get("dia_plan")
        plan_act = st.session_state.plan_local
        if dia_p:
            if dia_p not in plan_act["Dias_Completados"]:
                plan_act["Dias_Completados"].append(int(dia_p))
                plan_act["Dias_Completados"] = sorted(plan_act["Dias_Completados"])
            dur_plan = PLANES_DESENCADENADO[plan_act["Plan_Nombre"]]["duracion_dias"]
            if dia_p >= plan_act["Dia_Actual"] and plan_act["Dia_Actual"] < dur_plan:
                plan_act["Dia_Actual"] = int(dia_p) + 1
            guardar_plan_activo(plan_act)

        st.session_state.ultimo_resumen_guardado = {
            "ok": ok,
            "msg": msg,
            "titulo": registro["Titulo"],
            "duracion": dur_real,
            "series": series_hechas_vivo,
            "rpe": rpe_real,
            "candidatos_subida": candidatos_subida
        }
        st.rerun()

# ==============================================================================
# 11. CABECERA Y NAVEGACIÓN PRINCIPAL (4 PESTAÑAS CORTAS)
# ==============================================================================
df_hist_global = cargar_historial()
plan_actual = st.session_state.plan_local
meta_plan = PLANES_DESENCADENADO[plan_actual["Plan_Nombre"]]["meta_semanal"]
fechas_map_global, entrenos_7d_global, racha_sem_global, semana_estados_global = calcular_metricas_adherencia(
    df_hist_global, meta_semanal=meta_plan
)

col_head, col_stat = st.columns([2.4, 1.3])
with col_head:
    st.title("🔥 Desencadenado")
with col_stat:
    estado_txt = "🟢 Sheets OK" if SHEETS_CONN else "🟡 Local"
    st.caption(f"{estado_txt} · 📸 {len(FOTOS_DISPONIBLES)} fotos · 🔥 {entrenos_7d_global}/{meta_plan} sem")

tab_entreno, tab_progreso, tab_galeria, tab_coach = st.tabs([
    "🏋️ Hoy",
    "📈 Progreso",
    "📸 Fotos",
    "🤖 Coach"
])

# ==============================================================================
# PESTAÑA 1: ENTRENO DE HOY (PLAN 28D + CHECK-IN + CRONÓMETRO + PLAYER)
# ==============================================================================
with tab_entreno:
    # 1) Tarjeta Post-Entreno y Detector de Auto-Subida de Nivel
    resumen_g = st.session_state.ultimo_resumen_guardado
    if resumen_g:
        st.markdown(
            f"""
            <div class="summary-card">
              <div style="font-size:1.05rem; font-weight:800; color:#6EE7B7;">🎉 ¡Entreno Completado y Guardado!</div>
              <div style="font-size:0.88rem; color:#E2E8F0; margin-top:4px;">
                <strong>{resumen_g['titulo']}</strong> · ⏱️ {resumen_g['duracion']} min · 🔁 {resumen_g['series']} series · RPE {resumen_g['rpe']}/10
              </div>
              <div style="font-size:0.80rem; color:#A7F3D0; margin-top:4px;">{resumen_g['msg']}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        if resumen_g.get("candidatos_subida"):
            st.markdown("##### 🚀 Progresiones listas para subir de nivel (100% series con RPE ≤ 7):")
            cols_up = st.columns(min(len(resumen_g["candidatos_subida"]), 3))
            for i_u, cand in enumerate(resumen_g["candidatos_subida"]):
                with cols_up[i_u % 3]:
                    if st.button(
                        f"⬆️ Subir {cand['patron']} a N{cand['nivel_siguiente']}",
                        key=f"btn_lvlup_{cand['patron']}",
                        use_container_width=True
                    ):
                        pat_u = cand["patron"]
                        nv_u = cand["nivel_siguiente"]
                        st.session_state.progresiones_local[pat_u] = nv_u
                        st.session_state[f"hoy_niv_{pat_u}"] = nv_u
                        st.session_state[f"slider_prog_{pat_u}"] = nv_u
                        guardar_progresiones(st.session_state.progresiones_local)
                        st.session_state.ultimo_resumen_guardado["candidatos_subida"] = [
                            c for c in resumen_g["candidatos_subida"] if c["patron"] != pat_u
                        ]
                        st.toast(f"🎉 ¡{pat_u} actualizado a {cand['nuevo_nombre']}!")
                        st.rerun()

        if st.button("✖️ Cerrar resumen", key="btn_close_summary"):
            st.session_state.ultimo_resumen_guardado = None
            st.rerun()

    # 2) Banner del Plan Activo (21-28 días) + Barra visual semanal L-D
    info_plan = PLANES_DESENCADENADO[plan_actual["Plan_Nombre"]]
    dur_total_plan = info_plan["duracion_dias"]
    dia_act = min(plan_actual["Dia_Actual"], dur_total_plan)
    ciclo = info_plan["ciclo_semanal"]
    sesion_del_dia = ciclo[(dia_act - 1) % len(ciclo)]
    comp_count = len(plan_actual["Dias_Completados"])

    chips_semana = "".join([
        f"<div class='day-chip {est}'>{letra}<br>{num}{'✓' if est=='done' else ''}</div>"
        for letra, num, est in semana_estados_global
    ])

    st.markdown(
        f"""
        <div class="plan-banner">
          <div class="plan-header">
            <div>
              <div class="plan-title">🗓️ {plan_actual['Plan_Nombre']}</div>
              <div class="plan-sub">Toca hoy: <strong>{sesion_del_dia['etiqueta']}</strong> ({comp_count}/{dur_total_plan} días completados)</div>
            </div>
            <div class="plan-badge">Día {dia_act} / {dur_total_plan}</div>
          </div>
          <div class="week-strip">{chips_semana}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 3) Micro Check-in de 2 toques (Sueño + Articulaciones)
    usa_pills_top = hasattr(st, "pills")
    c_chk1, c_chk2 = st.columns([1.0, 1.4])
    with c_chk1:
        if usa_pills_top:
            s_val = st.pills(
                "Recuperación / Sueño hoy",
                options=["😴 Justo", "🙂 Normal", "⚡ A tope"],
                default=st.session_state.checkin_sueno,
                selection_mode="single",
                key="pills_sueno"
            )
            st.session_state.checkin_sueno = s_val or "🙂 Normal"
        else:
            st.session_state.checkin_sueno = st.select_slider(
                "Recuperación / Sueño hoy",
                options=["😴 Justo", "🙂 Normal", "⚡ A tope"],
                value=st.session_state.checkin_sueno
            )
    with c_chk2:
        if usa_pills_top:
            m_val = st.pills(
                "¿Alguna molestia articular hoy?",
                options=["Hombros", "Muñecas", "Rodillas", "Lumbar"],
                default=st.session_state.checkin_molestias,
                selection_mode="multi",
                key="pills_molestias"
            )
            st.session_state.checkin_molestias = m_val or []
        else:
            st.session_state.checkin_molestias = st.multiselect(
                "¿Alguna molestia articular hoy?",
                ["Hombros", "Muñecas", "Rodillas", "Lumbar"],
                default=st.session_state.checkin_molestias
            )

    # Botonera principal de 1 toque (Empezar Día del Plan + Rescate 7 min)
    b_plan, b_rescate = st.columns([1.65, 1.0])
    with b_plan:
        etiqueta_btn_plan = f"▶ Empezar Día {dia_act}: {sesion_del_dia['etiqueta']}"
        if st.button(etiqueta_btn_plan, type="primary", use_container_width=True):
            tipo_c = sesion_del_dia["tipo"]
            if tipo_c == "descanso":
                tipo_c = "rescate"
            st.session_state.rutina_actual = construir_rutina_directa(
                tipo_c,
                sueno=st.session_state.checkin_sueno,
                articulaciones=st.session_state.checkin_molestias,
                dia_plan=dia_act
            )
            st.session_state.checklist_series = {}
            st.session_state.reps_reales = {}
            st.session_state.idx_guiado = 0
            st.session_state.ultimo_resumen_guardado = None
            st.rerun()
    with b_rescate:
        if st.button("🛟 Rescate 7 min", use_container_width=True, help="Micro-sesión suave sin material para no romper tu racha en días complicados"):
            st.session_state.rutina_actual = construir_rutina_directa(
                "rescate",
                sueno=st.session_state.checkin_sueno,
                articulaciones=st.session_state.checkin_molestias,
                dia_plan=dia_act
            )
            st.session_state.checklist_series = {}
            st.session_state.reps_reales = {}
            st.session_state.idx_guiado = 0
            st.session_state.ultimo_resumen_guardado = None
            st.rerun()

    # 4) Panel desplegable para cambiar de Plan, ajustar niveles N1-N5 o generar con IA a medida
    with st.expander("⚙️ Cambiar Plan, Ajustar Niveles N1–N5 o Generar con IA", expanded=False):
        c_p1, c_p2 = st.columns([1.8, 1.0])
        with c_p1:
            nuevo_plan_sel = st.selectbox(
                "Plan / Reto Activo",
                list(PLANES_DESENCADENADO.keys()),
                index=list(PLANES_DESENCADENADO.keys()).index(plan_actual["Plan_Nombre"])
            )
            st.caption(PLANES_DESENCADENADO[nuevo_plan_sel]["descripcion"])
        with c_p2:
            st.write("")
            if st.button("🔄 Activar / Reiniciar Plan", use_container_width=True):
                nuevo_p = {
                    "Plan_Nombre": nuevo_plan_sel,
                    "Fecha_Inicio": date.today().isoformat(),
                    "Dia_Actual": 1,
                    "Dias_Completados": []
                }
                guardar_plan_activo(nuevo_p)
                st.session_state.rutina_actual = None
                st.toast(f"Plan activado: {nuevo_plan_sel}")
                st.rerun()

        st.markdown("##### 🎯 Niveles actuales (N1–N5 de *Desencadenado*)")
        st.selectbox(
            "Preajuste rápido de nivel",
            list(NIVELES_PREAJUSTE.keys()),
            key="sel_nivel_general",
            on_change=aplicar_preajuste_general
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

        st.markdown("##### ⚡ Generador Personalizado con IA")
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
            material = st.multiselect(
                "Material disponible",
                ["Solo suelo", "Barra dominadas", "Sillas / Mesa", "Balón / Rueda", "Bandas"],
                default=["Solo suelo", "Barra dominadas"]
            )
            foco_extra = st.text_input("Nota o foco extra", placeholder="Ej: Quiero hacer dominadas en formato EMOM...")

        b_ia, b_fb = st.columns([1.4, 1.0])
        with b_ia:
            lanzar_ia = st.button("⚡ Generar Rutina a Medida con IA", type="primary", use_container_width=True)
        with b_fb:
            lanzar_fb = st.button("🚀 Full Body Directo", use_container_width=True)

        if lanzar_fb:
            st.session_state.rutina_actual = construir_rutina_directa(
                "fullbody",
                sueno=st.session_state.checkin_sueno,
                articulaciones=st.session_state.checkin_molestias
            )
            st.session_state.checklist_series = {}
            st.session_state.reps_reales = {}
            st.session_state.idx_guiado = 0
            st.rerun()

        if lanzar_ia:
            ultimos_str = "Sin entrenos previos."
            if not df_hist_global.empty:
                ultimos = df_hist_global.tail(5)
                ultimos_str = "\n".join([
                    f"- {r.get('Fecha', '')}: {r.get('Titulo', '')} (RPE {r.get('RPE', '')}) -> {r.get('Ejercicios_Resumen', '')}"
                    for _, r in ultimos.iterrows()
                ])

            niveles_str = "\n".join([
                f"- {p}: Nivel {n}/5 ({PROGRESIONES_LIBRO[p][n-1]['nombre']} -> {PROGRESIONES_LIBRO[p][n-1]['foto']})"
                for p, n in st.session_state.progresiones_local.items()
            ])
            mol_str = ", ".join(st.session_state.checkin_molestias) if st.session_state.checkin_molestias else "Ninguna"

            prompt_rutina = f"""
Diseña una sesión siguiendo "Desencadenado: tu cuerpo es tu gimnasio" (Marcos Vázquez).

NIVELES DEL ATLETA (escala oficial N1-N5 del libro):
{niveles_str}

CHECK-IN DE HOY (IMPORTANTE - AUTO-REGULA LA CARGA):
- Sueño / Recuperación: {st.session_state.checkin_sueno} (si es "Justo", reduce 25% volumen y sube descansos +30s)
- Molestias articulares a proteger: {mol_str}

ÚLTIMOS ENTRENOS:
{ultimos_str}

PARÁMETROS:
- Formato: {tipo_sesion} | Tiempo: {duracion} min
- Material: {', '.join(material) if material else 'Solo suelo'}
- Foco extra: {foco_extra if foco_extra else 'Ninguno'}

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
            with st.spinner("Diseñando tu rutina auto-regulada..."):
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
                        st.session_state.idx_guiado = 0
                        st.rerun()
                    else:
                        st.error("Formato inesperado de la IA. Inténtalo de nuevo.")
                except Exception as e:
                    st.error(f"Error al generar la rutina: {e}")

    # 5) Cronómetro guiado por voz
    renderizar_cronometro_nativo()

    # 6) Workout Player / Tarjetas de rutina
    if st.session_state.rutina_actual:
        st.markdown("---")
        renderizar_tarjetas_rutina()
    else:
        st.info(f"👆 Pulsa **▶ Empezar Día {dia_act}** arriba para arrancar tu sesión del plan en 1 toque, o **🛟 Rescate 7 min** si hoy vas justo de tiempo.")

# ==============================================================================
# PESTAÑA 2: PROGRESO ESTILO BETTERME (KPIS + CALENDARIO 28D + RADAR + HISTORIAL)
# ==============================================================================
with tab_progreso:
    niveles_vals = list(st.session_state.progresiones_local.values())
    nivel_medio = sum(niveles_vals) / len(niveles_vals)
    pct_reto = int(round((len(plan_actual["Dias_Completados"]) / dur_total_plan) * 100))

    st.markdown(
        f"""
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">🔥 Racha Semanal</div>
            <div class="kpi-val">{racha_sem_global} sem</div>
            <div class="kpi-sub">Esta semana: {entrenos_7d_global} / {meta_plan}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">🎯 Reto Actual</div>
            <div class="kpi-val">{pct_reto}%</div>
            <div class="kpi-sub">Día {dia_act} de {dur_total_plan}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">🏆 Nivel Global</div>
            <div class="kpi-val">N{nivel_medio:.1f}</div>
            <div class="kpi-sub">Escala N1–N5</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">💪 Sesiones</div>
            <div class="kpi-val">{len(df_hist_global)}</div>
            <div class="kpi-sub">{int(pd.to_numeric(df_hist_global['Duracion_min'], errors='coerce').fillna(0).sum()) if not df_hist_global.empty else 0} min totales</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("#### 🗓️ Calendario de Consistencia (Últimos 28 días)")
    renderizar_calendario_28_dias(fechas_map_global)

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
    st.markdown("#### 📊 Historial de Entrenamientos")
    if not df_hist_global.empty:
        df_plot = df_hist_global.copy()
        df_plot["Fecha_corta"] = df_plot["Fecha"].astype(str).str.slice(0, 10)
        df_plot["Series_Totales"] = pd.to_numeric(df_plot["Series_Totales"], errors="coerce").fillna(0)
        fig_bar = px.bar(
            df_plot.tail(14),
            x="Fecha_corta",
            y="Series_Totales",
            color="Tipo_Sesion",
            title="Series completadas por sesión",
            template="plotly_dark"
        )
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#161B22", height=280)
        st.plotly_chart(fig_bar, use_container_width=True)
        st.dataframe(df_hist_global.iloc[::-1], use_container_width=True, hide_index=True)

        csv_backup = df_hist_global.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Descargar CSV", csv_backup, "historial_desencadenado.csv", "text/csv")
    else:
        st.info("Guarda tu primera sesión en la pestaña **🏋️ Hoy** para empezar a llenar tu calendario de 28 días.")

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
# PESTAÑA 4: COACH IA CONECTADO AL PLAN, HISTORIAL, PROGRESIONES Y FOTOS
# ==============================================================================
with tab_coach:
    st.subheader("🤖 Coach IA Desencadenado")
    st.caption("Conoce tu plan activo, tus niveles N1–N5, tu check-in de hoy, tus últimos entrenos y tus fotos del libro.")

    for msg in st.session_state.chat_desencadenado:
        with st.chat_message(msg["rol"]):
            st.markdown(msg["texto"])
            if msg["rol"] == "assistant" and msg.get("fotos"):
                cols_f = st.columns(min(len(msg["fotos"]), 2))
                for i_f, r_f in enumerate(msg["fotos"]):
                    with cols_f[i_f % 2]:
                        st.image(r_f, caption=os.path.basename(r_f), use_container_width=True)

    pregunta = st.chat_input("Ej: ¿Cómo adapto mis dominadas si hoy me molestan los hombros?")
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
                hist_ctx = "Sin sesiones previas."
                if not df_hist_global.empty:
                    hist_ctx = "; ".join([
                        f"{r.get('Fecha','')}: {r.get('Titulo','')} (RPE {r.get('RPE','')})"
                        for _, r in df_hist_global.tail(4).iterrows()
                    ])
                mol_ctx = ", ".join(st.session_state.checkin_molestias) if st.session_state.checkin_molestias else "Ninguna"

                contexto_vivo = (
                    f"[DATOS REALES — Plan: {plan_actual['Plan_Nombre']} (Día {dia_act}/{dur_total_plan}) | "
                    f"Check-in hoy: {st.session_state.checkin_sueno}, Molestias: {mol_ctx} | "
                    f"Niveles: {niveles_ctx} | Últimos entrenos: {hist_ctx}]\n\nPregunta: {pregunta}"
                )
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
