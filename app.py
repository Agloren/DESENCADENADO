import os
import re
import json
import zipfile
import unicodedata
from datetime import datetime, date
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
# 1. CONFIGURACIÓN DE PÁGINA Y CSS ESTILO "APP NATIVA / WEB.APP"
# ==============================================================================
st.set_page_config(
    page_title="Desencadenado Pro — Tu Cuerpo es tu Gimnasio",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="auto"
)

st.markdown(
    """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: transparent;}

    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 3rem !important;
        max-width: 1120px;
    }

    .exercise-card {
        background: linear-gradient(145deg, #161B22 0%, #1C2330 100%);
        border: 1px solid #2D3748;
        border-left: 4px solid #F97316;
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 10px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.28);
    }
    .exercise-card-done {
        border-left: 4px solid #10B981 !important;
        opacity: 0.88;
    }
    .exercise-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 4px;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin: 8px 0 10px 0;
    }
    .pill {
        background: #242E3F;
        color: #E2E8F0;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.80rem;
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
        padding: 8px 12px;
        font-size: 0.86rem;
        color: #CBD5E1;
        margin-top: 6px;
    }

    div[data-testid="stMetric"] {
        background: #161B22;
        border: 1px solid #2D3748;
        border-radius: 12px;
        padding: 12px 14px;
    }

    button[data-baseweb="tab"] {
        font-size: 0.96rem !important;
        font-weight: 600 !important;
        padding: 10px 18px !important;
    }

    .stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        min-height: 44px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ==============================================================================
# 2. CATÁLOGO DE PROGRESIONES DE "DESENCADENADO" (4 PATRONES)
# ==============================================================================
PROGRESIONES_LIBRO = {
    "Empuje": [
        "1. Flexiones contra la pared",
        "2. Flexiones inclinadas (mesa/banco)",
        "3. Flexiones de rodillas",
        "4. Flexiones clásicas estrictas",
        "5. Flexiones diamante / cerradas",
        "6. Flexiones declinadas (pies elevados)",
        "7. Fondos en paralelas / Flexiones en pica",
        "8. Flexiones arquero",
        "9. Flexiones en pino asistidas (HSPU)",
        "10. Flexiones a una mano / Pino libre"
    ],
    "Tirón": [
        "1. Remo en puerta / inclinado alto",
        "2. Remo invertido rodillas flexionadas",
        "3. Remo invertido piernas estiradas",
        "4. Colgado activo + retracción escapular",
        "5. Dominadas excéntricas (negativas lentas)",
        "6. Dominadas asistidas con banda",
        "7. Dominadas supinas (Chin-ups)",
        "8. Dominadas pronas estrictas (Pull-ups)",
        "9. Dominadas arquero / L-Sit Pull-ups",
        "10. Muscle-up / Dominada a una mano"
    ],
    "Pierna": [
        "1. Sentadilla asistida (silla/marco)",
        "2. Sentadilla al aire (profunda)",
        "3. Zancadas hacia atrás / Split Squat",
        "4. Sentadilla búlgara (pie trasero elevado)",
        "5. Puente de glúteo a una pierna",
        "6. Sentadilla cosaca / lateral profunda",
        "7. Sentadilla camarón (Shrimp Squat)",
        "8. Pistol Squat asistida (anillas/banco)",
        "9. Pistol Squat estricta completa",
        "10. Pistol con lastre / Saltos pliométricos"
    ],
    "Core": [
        "1. Plancha inclinada / Dead Bug",
        "2. Plancha frontal estricta (60s)",
        "3. Plancha lateral + Bird-Dog",
        "4. Hollow Body (posición barco)",
        "5. Elevaciones de rodillas en suelo",
        "6. Elevaciones de rodillas colgado",
        "7. L-Sit en suelo (pies asistidos / tuck)",
        "8. L-Sit estricta en paralelas o suelo",
        "9. Elevaciones de piernas a la barra (Toes to Bar)",
        "10. Rueda abdominal de pie / Dragon Flag"
    ]
}

# ==============================================================================
# 3. BIBLIOTECA AUTOMÁTICA DE FOTOS (BUSCA EN TODO EL REPO Y DESCOMPRIME ZIPS)
# ==============================================================================
CARPETA_FOTOS_EXTRAIDAS = "fotos_ejercicios_extraidas"
EXTENSIONES_IMG = (".jpg", ".jpeg", ".png", ".webp")
STOPWORDS = {
    "con", "una", "uno", "las", "los", "del", "para", "por", "sin",
    "sobre", "desde", "hacia", "tipo", "nivel", "estricto", "estrictas", "clasica", "clasicas"
}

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

    # 1. Buscar y descomprimir cualquier archivo .zip en el repositorio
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

    # 2. Indexar TODAS las imágenes en cualquier carpeta o subcarpeta del repositorio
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

def buscar_foto_ejercicio(nombre_ejercicio, foto_archivo="", keyword=""):
    if not FOTOS_DISPONIBLES:
        return None

    # 1. Coincidencia exacta por nombre de archivo elegido por Gemini
    if foto_archivo:
        if foto_archivo in FOTOS_DISPONIBLES:
            return FOTOS_DISPONIBLES[foto_archivo]
        fa_base = os.path.basename(foto_archivo).strip().lower()
        for fname, ruta in FOTOS_DISPONIBLES.items():
            if fname.lower() == fa_base:
                return ruta

    # 2. Búsqueda inteligente por tokens y raíces (resuelve singular/plural y acentos)
    consulta = normalizar_texto(f"{nombre_ejercicio} {keyword} {foto_archivo}")
    palabras_q = [p for p in consulta.split() if len(p) >= 3 and p not in STOPWORDS]
    if not palabras_q:
        return None
    raices_q = [raiz_palabra(p) for p in palabras_q]

    mejor_ruta = None
    mejor_score = 0
    for fname, ruta in FOTOS_DISPONIBLES.items():
        fn_norm = normalizar_texto(os.path.splitext(fname)[0])
        tokens_fn = fn_norm.split()
        score = 0
        for p, r in zip(palabras_q, raices_q):
            if p in tokens_fn:
                score += 4
            elif p in fn_norm:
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
# 4. BARRA LATERAL: BIBLIOTECA VISUAL DE EJERCICIOS (VERIFICACIÓN INMEDIATA)
# ==============================================================================
st.sidebar.title("📸 Biblioteca de Ejercicios")
if FOTOS_DISPONIBLES:
    st.sidebar.success(f"✅ {len(FOTOS_DISPONIBLES)} fotos detectadas en el repositorio")
    filtro_foto = st.sidebar.text_input("Buscar foto por nombre:", placeholder="Ej: flexion, dominada, pistol...")
    nombres_ordenados = sorted(FOTOS_DISPONIBLES.keys())
    if filtro_foto:
        f_norm = normalizar_texto(filtro_foto)
        nombres_ordenados = [n for n in nombres_ordenados if f_norm in normalizar_texto(n)]

    foto_sel = st.sidebar.selectbox(
        "Ver foto del libro:",
        ["Selecciona un ejercicio..."] + nombres_ordenados
    )
    if foto_sel != "Selecciona un ejercicio...":
        st.sidebar.image(FOTOS_DISPONIBLES[foto_sel], caption=foto_sel, use_container_width=True)
else:
    st.sidebar.warning(
        "⚠️ No se detectó ninguna imagen (.jpg/.png/.zip) en el repositorio. "
        "Verifica que tu carpeta de fotos o el archivo `.zip` estén subidos a GitHub."
    )

# ==============================================================================
# 5. CONEXIÓN CON GOOGLE SHEETS (PERSISTENCIA REAL CON FALLBACK LOCAL)
# ==============================================================================
@st.cache_resource
def conectar_google_sheets():
    if not TIENE_GSPREAD:
        return None, "Librería `gspread` no instalada."
    if "gcp_service_account" not in st.secrets or "SHEET_ID" not in st.secrets:
        return None, "Sin credenciales de Google Sheets en Secrets (usando modo local temporal)."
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
                ws_prog.append_row([patron, 4, lista[3], date.today().isoformat()])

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
            return True, "✅ Sesión guardada permanentemente en tu Google Sheet."
        except Exception as e:
            return False, f"No se pudo guardar en Google Sheets ({e}). Guardada en memoria local."
    st.session_state.historial_local.append(registro_dict)
    return True, "✅ Sesión guardada en la memoria de esta sesión (conecta Google Sheets para persistencia permanente)."

def cargar_progresiones():
    defaults = {"Empuje": 4, "Tirón": 4, "Pierna": 4, "Core": 4}
    if SHEETS_CONN:
        try:
            filas = SHEETS_CONN["progresiones"].get_all_records()
            for f in filas:
                p = f.get("Patron")
                if p in defaults:
                    defaults[p] = int(f.get("Nivel_Actual", 4))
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
                ej = PROGRESIONES_LIBRO[patron][nivel - 1]
                ws.append_row([patron, nivel, ej, hoy])
            return True, "✅ Niveles de progresión guardados en Google Sheets."
        except Exception as e:
            return False, f"Error al guardar en Sheets: {e}"
    return True, "✅ Niveles actualizados en memoria local."

# ==============================================================================
# 6. CRONÓMETRO NATIVO HTML/JS (DESCANSOS, TABATA Y EMOM CON SONIDO WEB AUDIO)
# ==============================================================================
def renderizar_cronometro_nativo():
    html_timer = """
    <div id="timer-app" style="
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background: linear-gradient(145deg, #111827 0%, #1E293B 100%);
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 16px;
        color: #F8FAFC;
        box-shadow: 0 6px 20px rgba(0,0,0,0.35);
    ">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
        <div style="font-weight:700; font-size:0.95rem; letter-spacing:0.3px;">⏱️ CRONÓMETRO DE ENTRENO</div>
        <div style="display:flex; gap:6px;">
          <button onclick="setMode('rest')" id="btn-mode-rest" class="m-btn active">Descanso</button>
          <button onclick="setMode('tabata')" id="btn-mode-tabata" class="m-btn">Tabata 20/10</button>
          <button onclick="setMode('emom')" id="btn-mode-emom" class="m-btn">EMOM 60s</button>
        </div>
      </div>

      <div style="text-align:center; padding:8px 0;">
        <div id="phase-label" style="font-size:0.82rem; font-weight:700; text-transform:uppercase; color:#FDBA74; letter-spacing:1.2px;">LISTO — DESCANSO</div>
        <div id="time-display" style="font-size:3.1rem; font-weight:800; font-variant-numeric:tabular-nums; line-height:1.1; margin:4px 0; color:#FFFFFF;">01:30</div>
        <div id="round-display" style="font-size:0.84rem; color:#94A3B8; min-height:18px;"></div>
      </div>

      <div id="presets-rest" style="display:flex; justify-content:center; flex-wrap:wrap; gap:6px; margin-bottom:12px;">
        <button onclick="setRest(30)" class="p-btn">30s</button>
        <button onclick="setRest(60)" class="p-btn">60s</button>
        <button onclick="setRest(90)" class="p-btn">90s</button>
        <button onclick="setRest(120)" class="p-btn">2 min</button>
        <button onclick="setRest(180)" class="p-btn">3 min</button>
      </div>

      <div id="presets-tabata" style="display:none; justify-content:center; gap:10px; margin-bottom:12px; font-size:0.82rem; color:#CBD5E1; align-items:center;">
        <label>Trabajo(s): <input id="t-work" type="number" value="20" min="5" max="120" style="width:52px; background:#0F172A; color:#fff; border:1px solid #475569; border-radius:6px; padding:3px; text-align:center;"></label>
        <label>Desc.(s): <input id="t-rest" type="number" value="10" min="5" max="120" style="width:52px; background:#0F172A; color:#fff; border:1px solid #475569; border-radius:6px; padding:3px; text-align:center;"></label>
        <label>Rondas: <input id="t-rounds" type="number" value="8" min="1" max="30" style="width:48px; background:#0F172A; color:#fff; border:1px solid #475569; border-radius:6px; padding:3px; text-align:center;"></label>
      </div>

      <div id="presets-emom" style="display:none; justify-content:center; gap:10px; margin-bottom:12px; font-size:0.82rem; color:#CBD5E1; align-items:center;">
        <label>Intervalo(s): <input id="e-sec" type="number" value="60" min="20" max="180" style="width:56px; background:#0F172A; color:#fff; border:1px solid #475569; border-radius:6px; padding:3px; text-align:center;"></label>
        <label>Rondas: <input id="e-rounds" type="number" value="10" min="1" max="40" style="width:50px; background:#0F172A; color:#fff; border:1px solid #475569; border-radius:6px; padding:3px; text-align:center;"></label>
      </div>

      <div style="display:flex; justify-content:center; gap:10px;">
        <button onclick="startPause()" id="btn-start" style="flex:1; max-width:170px; background:#F97316; color:#fff; border:none; border-radius:10px; padding:10px 14px; font-weight:700; font-size:0.95rem; cursor:pointer;">▶ Iniciar</button>
        <button onclick="resetTimer()" style="background:#334155; color:#F8FAFC; border:none; border-radius:10px; padding:10px 16px; font-weight:600; font-size:0.9rem; cursor:pointer;">↺ Reset</button>
      </div>
    </div>

    <style>
      .m-btn {
        background:#0F172A; color:#CBD5E1; border:1px solid #334155;
        border-radius:8px; padding:5px 10px; font-size:0.78rem; font-weight:600; cursor:pointer;
      }
      .m-btn.active { background:#F97316; color:#FFFFFF; border-color:#F97316; }
      .p-btn {
        background:#1E293B; color:#E2E8F0; border:1px solid #475569;
        border-radius:8px; padding:5px 11px; font-size:0.80rem; font-weight:600; cursor:pointer;
      }
      .p-btn:hover { border-color:#F97316; color:#FDBA74; }
    </style>

    <script>
      let mode = 'rest';
      let running = false;
      let timerId = null;
      let remaining = 90;
      let restSetting = 90;
      let currentRound = 1;
      let totalRounds = 8;
      let isWork = true;
      let audioCtx = null;

      function beep(freq, duration, vol=0.22) {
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
          rDisp.textContent = 'Minuto / Ronda ' + currentRound + ' de ' + totalRounds;
        }
      }

      function setMode(m) {
        stopTimer();
        mode = m;
        ['rest','tabata','emom'].forEach(k => {
          document.getElementById('btn-mode-' + k).classList.toggle('active', k === m);
          document.getElementById('presets-' + k).style.display = (k === m) ? 'flex' : 'none';
        });
        resetTimer();
      }

      function setRest(sec) {
        stopTimer();
        restSetting = sec;
        remaining = sec;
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
            document.getElementById('phase-label').textContent = '✅ ¡LISTO PARA LA SIGUIENTE SERIE!';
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
          beep(880, 0.12, 0.18);
          running = true;
          document.getElementById('btn-start').textContent = '⏸ Pausar';
          document.getElementById('btn-start').style.background = '#0284C7';
          updateUI();
          timerId = setInterval(tick, 1000);
        }
      }
      updateUI();
    </script>
    """
    components.html(html_timer, height=255)

# ==============================================================================
# 7. MODELO GEMINI CON EL CATÁLOGO EXACTO DE FOTOS INYECTADO
# ==============================================================================
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])

INSTRUCCIONES_BASE = """
Actúa como un Entrenador Experto en Calistenia y Entrenamiento con el Peso Corporal, fiel a la filosofía y progresiones del libro "Desencadenado: tu cuerpo es tu gimnasio" de Marcos Vázquez (Fitness Revolucionario).

REGLA CRÍTICA SOBRE FOTOS DE EJERCICIOS:
Dispones de este catálogo exacto de archivos de imágenes en el repositorio: [__LISTA_FOTOS__].
- Cuando generes rutinas en JSON, rellena siempre el campo `"foto_archivo"` con el nombre EXACTO del archivo de esa lista que mejor corresponda al ejercicio (o `""` solo si no existe ninguna foto relacionada).
- Cuando respondas en el Coach IA hablando de ejercicios, menciona entre paréntesis el nombre exacto del archivo de imagen correspondiente de esa lista para que la aplicación muestre la foto automáticamente debajo de tu respuesta.

PRINCIPIOS CLAVE DEL MÉTODO DESENCADENADO:
1. Prioriza ejercicios multiarticulares y movimientos naturales en 4 patrones básicos:
   - Empuje (flexiones en sus progresiones, fondos, pino/HSPU).
   - Tirón (remos invertidos, dominadas supinas/pronas, anillas).
   - Pierna / Cadera (sentadillas, zancadas, búlgara, puentes de glúteo, cosaca, pistol squat).
   - Core / Estabilidad (planchas, hollow body, elevaciones de piernas, L-sit).
2. Sobrecarga progresiva sin máquinas: se progresa cambiando palancas (progresión más difícil), reduciendo descansos, controlando el tempo/pausas isométricas o aumentando densidad (EMOM / circuitos / Tabata).
3. Respeto articular y prevención: incluir siempre breve calentamiento articular/activación (3-5 min) y adaptar cualquier ejercicio si el usuario reporta molestias sin perder el estímulo.
4. En sesiones de Fuerza pura: 3-5 series por ejercicio, 5-12 repeticiones (o 20-45s isométricos), descansos de 90-150 segundos dejando 1-2 repeticiones en recámara (RIR 1-2).
5. En sesiones Metabólicas / HIIT / Tabata: ejercicios seguros que permitan buena técnica bajo fatiga.
6. Tono claro, directo, práctico y motivador en español de España.
"""

INSTRUCCIONES_DESENCADENADO = INSTRUCCIONES_BASE.replace("__LISTA_FOTOS__", LISTA_FOTOS_TXT)

modelo = genai.GenerativeModel(
    model_name="gemini-flash-lite-latest",
    system_instruction=INSTRUCCIONES_DESENCADENADO
)

# ==============================================================================
# 8. ESTADO DE SESIÓN INICIAL
# ==============================================================================
if "historial_local" not in st.session_state:
    st.session_state.historial_local = []
if "progresiones_local" not in st.session_state:
    st.session_state.progresiones_local = cargar_progresiones()
if "rutina_actual" not in st.session_state:
    st.session_state.rutina_actual = None
if "checklist_series" not in st.session_state:
    st.session_state.checklist_series = {}
if "chat_desencadenado" not in st.session_state:
    st.session_state.chat_desencadenado = []

# ==============================================================================
# 9. FRAGMENTO INTERACTIVO DE TARJETAS CON FOTOS VISIBLES DE INMEDIATO
# ==============================================================================
@st.fragment
def renderizar_tarjetas_rutina():
    rutina = st.session_state.rutina_actual
    if not rutina:
        return

    col_tit, col_ver = st.columns([2.5, 1.0])
    with col_tit:
        st.markdown(f"### 🎯 {rutina.get('titulo', 'Sesión Desencadenado')}")
    with col_ver:
        mostrar_fotos_cards = st.toggle("🖼️ Mostrar fotos siempre", value=True, key="toggle_fotos_cards")

    if rutina.get("resumen"):
        st.caption(rutina["resumen"])

    if rutina.get("calentamiento"):
        with st.expander("🔥 Calentamiento y Activación (3-5 min)", expanded=False):
            for paso in rutina["calentamiento"]:
                st.markdown(f"- {paso}")

    ejercicios = rutina.get("ejercicios", [])
    series_hechas_total = 0
    series_plan_total = 0

    for idx, ej in enumerate(ejercicios):
        num_series = int(ej.get("series", 3))
        series_plan_total += num_series
        ej_key = f"ej_{idx}"
        if ej_key not in st.session_state.checklist_series:
            st.session_state.checklist_series[ej_key] = [False] * num_series

        estados = st.session_state.checklist_series[ej_key]
        if len(estados) != num_series:
            estados = [False] * num_series
            st.session_state.checklist_series[ej_key] = estados

        completado_ej = all(estados)
        series_hechas_total += sum(estados)
        clase_extra = " exercise-card-done" if completado_ej else ""

        nombre = ej.get("nombre", f"Ejercicio {idx+1}")
        patron = ej.get("patron", "General")
        reps = ej.get("reps_o_tiempo", "8-12 reps")
        descanso = ej.get("descanso_seg", 90)
        clave = ej.get("clave_tecnica", "Mantén el core firme y control total en la fase excéntrica.")
        foto_archivo = ej.get("foto_archivo", "")
        foto_kw = ej.get("foto_keyword", "")
        ruta_foto = buscar_foto_ejercicio(nombre, foto_archivo=foto_archivo, keyword=foto_kw)

        if ruta_foto and mostrar_fotos_cards:
            col_info, col_img = st.columns([1.85, 1.0])
        else:
            col_info, col_img = st.container(), None

        with col_info:
            st.markdown(
                f"""
                <div class="exercise-card{clase_extra}">
                  <div class="exercise-title">{'✅ ' if completado_ej else ''}{idx+1}. {nombre}</div>
                  <div class="badge-row">
                    <span class="pill pill-accent">{patron}</span>
                    <span class="pill">🔁 {num_series} series × {reps}</span>
                    <span class="pill">⏱️ Descanso: {descanso}s</span>
                  </div>
                  <div class="cue-box">💡 <strong>Clave técnica:</strong> {clave}</div>
                </div>
                """,
                unsafe_allow_html=True
            )
            cols_s = st.columns(min(num_series, 6))
            for s_i in range(num_series):
                with cols_s[s_i % 6]:
                    marcado = st.checkbox(
                        f"S{s_i+1}",
                        value=estados[s_i],
                        key=f"chk_{idx}_{s_i}_{rutina.get('id_sesion', '0')}"
                    )
                    st.session_state.checklist_series[ej_key][s_i] = marcado

        if col_img is not None and ruta_foto:
            with col_img:
                st.image(ruta_foto, caption=os.path.basename(ruta_foto), use_container_width=True)

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    progreso = (series_hechas_total / series_plan_total) if series_plan_total > 0 else 0.0
    st.progress(progreso, text=f"Progreso de la sesión: {series_hechas_total} / {series_plan_total} series completadas ({int(progreso*100)}%)")

    if rutina.get("vuelta_calma"):
        with st.expander("🧘 Vuelta a la calma / Movilidad final", expanded=False):
            for paso in rutina["vuelta_calma"]:
                st.markdown(f"- {paso}")

    st.markdown("---")
    st.markdown("#### 💾 Finalizar y Guardar Sesión")
    c_dur, c_rpe, c_not = st.columns([1, 1, 2])
    with c_dur:
        dur_real = st.number_input("Duración real (min)", 5, 120, int(rutina.get("duracion_estimada", 35)), step=5)
    with c_rpe:
        rpe_real = st.slider("Esfuerzo percibido (RPE 1-10)", 1, 10, 7)
    with c_not:
        notas_fin = st.text_input("Sensaciones / marcas (ej. 'Subí 2 reps en dominadas, hombro bien')", "")

    if st.button("💾 Guardar Entreno en Historial", type="primary", use_container_width=True):
        resumen_ej = " | ".join([
            f"{e.get('nombre')} ({sum(st.session_state.checklist_series.get(f'ej_{i}', []))}/{e.get('series', 3)}×{e.get('reps_o_tiempo')})"
            for i, e in enumerate(ejercicios)
        ])
        registro = {
            "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Tipo_Sesion": rutina.get("tipo_sesion", "Fuerza"),
            "Titulo": rutina.get("titulo", "Entreno Desencadenado"),
            "Duracion_min": int(dur_real),
            "RPE": int(rpe_real),
            "Series_Totales": int(series_hechas_total),
            "Notas": notas_fin,
            "Ejercicios_Resumen": resumen_ej
        }
        ok, msg = guardar_sesion_en_historial(registro)
        if ok:
            st.success(msg)
        else:
            st.warning(msg)

# ==============================================================================
# 10. CABECERA Y NAVEGACIÓN PRINCIPAL (3 PESTAÑAS)
# ==============================================================================
col_head, col_stat = st.columns([3, 1.3])
with col_head:
    st.title("🔥 Desencadenado — Tu Cuerpo es tu Gimnasio")
with col_stat:
    st.write("")
    if SHEETS_CONN:
        st.success("🟢 Google Sheets conectado")
    else:
        st.info("🟡 Modo local (Sheets opcional)")

tab_entreno, tab_progreso, tab_coach = st.tabs([
    "🏋️ Entreno de Hoy",
    "📈 Progresiones y Estadísticas",
    "🤖 Coach IA Desencadenado"
])

# ==============================================================================
# PESTAÑA 1: ENTRENO DE HOY (GENERADOR + CRONÓMETRO + TARJETAS INTERACTIVAS)
# ==============================================================================
with tab_entreno:
    col_cfg, col_timer = st.columns([1.25, 1.0])

    with col_cfg:
        st.markdown("#### ⚙️ Configura tu sesión de hoy")
        c1, c2 = st.columns(2)
        with c1:
            tipo_sesion = st.selectbox(
                "Formato de sesión",
                [
                    "Fuerza Calistenia (Full Body)",
                    "Empuje + Core",
                    "Tirón + Pierna",
                    "Circuito Metabólico",
                    "Tabata / HIIT Express",
                    "Movilidad y Recuperación"
                ]
            )
            duracion = st.slider("Tiempo disponible (min)", 10, 60, 30, step=5)
        with c2:
            energia = st.select_slider(
                "Nivel de energía hoy",
                options=["Baja (suave)", "Media", "Alta", "A tope"],
                value="Alta"
            )
            material = st.multiselect(
                "Material disponible",
                ["Solo suelo", "Barra de dominadas", "Anillas / TRX", "Paralelas / Sillas", "Bandas elásticas"],
                default=["Solo suelo", "Barra de dominadas"]
            )

        molestias = st.text_input(
            "¿Alguna molestia o foco especial hoy?",
            placeholder="Ej: Hombro derecho cargado, quiero dar prioridad a dominadas y core..."
        )

        if st.button("⚡ Generar Rutina Personalizada", type="primary", use_container_width=True):
            df_hist = cargar_historial()
            ultimos_str = "Sin entrenos previos registrados."
            if not df_hist.empty:
                ultimos = df_hist.tail(5)
                ultimos_str = "\n".join([
                    f"- {r.get('Fecha', '')}: {r.get('Titulo', '')} ({r.get('Tipo_Sesion', '')}, RPE {r.get('RPE', '')}) -> {r.get('Ejercicios_Resumen', '')}"
                    for _, r in ultimos.iterrows()
                ])

            niveles_act = st.session_state.progresiones_local
            niveles_str = "\n".join([
                f"- {p}: Nivel {n}/10 ({PROGRESIONES_LIBRO[p][n-1]})"
                for p, n in niveles_act.items()
            ])

            prompt_rutina = f"""
Diseña una sesión de entrenamiento siguiendo el método "Desencadenado: tu cuerpo es tu gimnasio" (Marcos Vázquez).

NIVELES ACTUALES DE PROGRESIÓN DEL USUARIO:
{niveles_str}

ÚLTIMOS ENTRENOS REGISTRADOS (evita repetir exactamente los mismos patrones con fatiga alta):
{ultimos_str}

PARÁMETROS DE HOY:
- Formato: {tipo_sesion}
- Tiempo disponible: {duracion} minutos
- Energía: {energia}
- Material disponible: {', '.join(material) if material else 'Solo suelo'}
- Molestias / peticiones especiales: {molestias if molestias else 'Ninguna'}

FOTOS DISPONIBLES EN EL REPOSITORIO (elige el nombre EXACTO del archivo para "foto_archivo" en cada ejercicio):
[{LISTA_FOTOS_TXT}]

Devuelve ÚNICAMENTE un objeto JSON válido (sin texto fuera del JSON) con esta estructura exacta:
{{
  "titulo": "Título atractivo y concreto de la sesión",
  "resumen": "Explicación breve en 1-2 frases del objetivo biomecánico de hoy",
  "duracion_estimada": {duracion},
  "calentamiento": ["Paso 1 (ej. Movilidad escapular 60s)", "Paso 2", "Paso 3"],
  "ejercicios": [
    {{
      "nombre": "Nombre claro del ejercicio adaptado a su nivel",
      "patron": "Empuje | Tirón | Pierna | Core | Metabólico",
      "series": 4,
      "reps_o_tiempo": "6-8 reps",
      "descanso_seg": 90,
      "clave_tecnica": "1 consejo técnico preciso y accionable",
      "foto_archivo": "NOMBRE_EXACTO_DEL_ARCHIVO_DE_LA_LISTA.jpg",
      "foto_keyword": "palabra clave simple del ejercicio"
    }}
  ],
  "vuelta_calma": ["Estiramiento 1", "Estiramiento 2"]
}}
Incluye entre 4 y 6 ejercicios perfectamente ajustados a los {duracion} minutos.
"""
            with st.spinner("Diseñando tu rutina con tus progresiones e historial..."):
                try:
                    resp = modelo.generate_content(prompt_rutina)
                    match = re.search(r"\{.*\}", resp.text, re.DOTALL)
                    if match:
                        rutina_json = json.loads(match.group(0))
                        rutina_json["tipo_sesion"] = tipo_sesion
                        rutina_json["id_sesion"] = datetime.now().strftime("%H%M%S")
                        st.session_state.rutina_actual = rutina_json
                        st.session_state.checklist_series = {}
                        st.rerun()
                    else:
                        st.error("La IA no devolvió el formato esperado. Vuelve a pulsar el botón.")
                except Exception as e:
                    st.error(f"Error al generar la rutina: {e}")

    with col_timer:
        renderizar_cronometro_nativo()

    st.markdown("---")
    if st.session_state.rutina_actual:
        renderizar_tarjetas_rutina()
    else:
        st.info("👆 Configura tu tiempo y material arriba y pulsa **Generar Rutina Personalizada** para ver tus tarjetas interactivas con checklist y fotos.")

# ==============================================================================
# PESTAÑA 2: PROGRESIONES Y ESTADÍSTICAS (RADAR + HISTORIAL GOOGLE SHEETS)
# ==============================================================================
with tab_progreso:
    st.subheader("📈 Mapa de Progresiones y Panel de Evolución")

    col_niveles, col_radar = st.columns([1.25, 1.0])

    with col_niveles:
        st.markdown("#### 🎯 Tu Nivel Actual en los 4 Patrones de *Desencadenado*")
        st.caption("Ajusta el peldaño que dominas hoy en cada patrón. El generador de rutinas y el Coach IA usarán estos niveles.")

        nuevos_niveles = {}
        for patron, lista_ej in PROGRESIONES_LIBRO.items():
            nivel_prev = st.session_state.progresiones_local.get(patron, 4)
            nivel_sel = st.slider(
                f"**{patron}** — {lista_ej[nivel_prev - 1]}",
                min_value=1, max_value=10, value=int(nivel_prev),
                key=f"slider_prog_{patron}"
            )
            nuevos_niveles[patron] = nivel_sel
            st.caption(f"↳ Nivel {nivel_sel}/10: **{lista_ej[nivel_sel - 1]}**" + (f" → *Siguiente reto: {lista_ej[nivel_sel]}*" if nivel_sel < 10 else " 🏆 *¡Nivel máximo alcanzado!*"))

        if st.button("💾 Guardar Mis Niveles de Progresión", type="primary"):
            ok, msg = guardar_progresiones(nuevos_niveles)
            if ok:
                st.success(msg)
            else:
                st.warning(msg)

    with col_radar:
        st.markdown("#### 🕸️ Equilibrio de Calistenia")
        patrones_rad = list(nuevos_niveles.keys())
        valores_rad = list(nuevos_niveles.values())
        fig_radar = go.Figure()
        fig_radar.add_trace(go.Scatterpolar(
            r=valores_rad + [valores_rad[0]],
            theta=patrones_rad + [patrones_rad[0]],
            fill="toself",
            fillcolor="rgba(249, 115, 22, 0.28)",
            line=dict(color="#F97316", width=3),
            name="Nivel actual"
        ))
        fig_radar.update_layout(
            polar=dict(
                bgcolor="#161B22",
                radialaxis=dict(visible=True, range=[0, 10], gridcolor="#334155", tickfont=dict(color="#94A3B8")),
                angularaxis=dict(gridcolor="#334155", tickfont=dict(color="#F8FAFC", size=13))
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=40, r=40, t=25, b=25),
            height=340,
            showlegend=False
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    st.markdown("---")
    st.markdown("#### 📊 Historial de Entrenamientos")
    df_hist = cargar_historial()

    if not df_hist.empty:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Sesiones totales", len(df_hist))
        k2.metric("Minutos acumulados", f"{int(pd.to_numeric(df_hist['Duracion_min'], errors='coerce').fillna(0).sum())} min")
        k3.metric("Series completadas", int(pd.to_numeric(df_hist["Series_Totales"], errors="coerce").fillna(0).sum()))
        rpe_med = pd.to_numeric(df_hist["RPE"], errors="coerce").mean()
        k4.metric("RPE medio", f"{rpe_med:.1f} / 10" if pd.notna(rpe_med) else "-")

        df_plot = df_hist.copy()
        df_plot["Fecha_corta"] = df_plot["Fecha"].astype(str).str.slice(0, 10)
        df_plot["Series_Totales"] = pd.to_numeric(df_plot["Series_Totales"], errors="coerce").fillna(0)
        fig_bar = px.bar(
            df_plot.tail(14),
            x="Fecha_corta",
            y="Series_Totales",
            color="Tipo_Sesion",
            title="Series completadas en las últimas sesiones",
            template="plotly_dark"
        )
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#161B22", height=300)
        st.plotly_chart(fig_bar, use_container_width=True)

        st.dataframe(df_hist.iloc[::-1], use_container_width=True, hide_index=True)

        csv_backup = df_hist.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Descargar historial en CSV", csv_backup, "historial_desencadenado.csv", "text/csv")
    else:
        st.info("Aún no tienes entrenamientos guardados. Genera y guarda tu primera sesión en la pestaña **🏋️ Entreno de Hoy**.")

# ==============================================================================
# PESTAÑA 3: COACH IA CONECTADO AL HISTORIAL, PROGRESIONES Y FOTOS
# ==============================================================================
with tab_coach:
    st.subheader("🤖 Coach IA Desencadenado (Con acceso a tu Historial, Niveles y Fotos)")
    st.caption("Pregúntale cómo desbloquear una progresión, adaptar un ejercicio por molestias o pedir fotos técnicas del libro.")

    for msg in st.session_state.chat_desencadenado:
        with st.chat_message(msg["rol"]):
            st.markdown(msg["texto"])
            if msg["rol"] == "assistant" and msg.get("fotos"):
                cols_f = st.columns(min(len(msg["fotos"]), 2))
                for i_f, r_f in enumerate(msg["fotos"]):
                    with cols_f[i_f % 2]:
                        st.image(r_f, caption=os.path.basename(r_f), use_container_width=True)

    pregunta = st.chat_input("Ej: ¿Cómo paso de flexiones diamante a flexiones arquero sin sobrecargar las muñecas?")
    if pregunta:
        st.session_state.chat_desencadenado.append({"rol": "user", "texto": pregunta})
        with st.chat_message("user"):
            st.markdown(pregunta)

        with st.chat_message("assistant"):
            try:
                niveles_ctx = ", ".join([
                    f"{p}: Nv.{n} ({PROGRESIONES_LIBRO[p][n-1]})"
                    for p, n in st.session_state.progresiones_local.items()
                ])
                df_h = cargar_historial()
                hist_ctx = "Sin sesiones previas."
                if not df_h.empty:
                    hist_ctx = "; ".join([
                        f"{r.get('Fecha','')}: {r.get('Titulo','')} (RPE {r.get('RPE','')})"
                        for _, r in df_h.tail(4).iterrows()
                    ])

                contexto_vivo = f"[DATOS REALES DEL ATLETA — Niveles: {niveles_ctx} | Últimos entrenos: {hist_ctx}]\n\nPregunta: {pregunta}"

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
