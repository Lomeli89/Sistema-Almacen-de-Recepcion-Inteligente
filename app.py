import streamlit as st
import pandas as pd
import json
import requests
import base64
from PIL import Image
import io

# --- CONFIGURACIÓN DE LA APP ---
st.set_page_config(page_title="Sistema Almacén Decameron", page_icon="🏨", layout="wide")

# ==========================================
# 🔑 TU LLAVE MAESTRA (YA CONFIGURADA)
# ==========================================
API_KEY = "AIzaSyAy75IK2FGhyJkhJFi-f3hYAPDr19heb-I"
# ==========================================

st.title("🏨 Decameron - Sistema de Recepción Inteligente")
st.markdown(f"**Estado del Sistema:** ✅ Conectado | **Usuario:** Ángel Lomelí")

# --- BARRA LATERAL ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2821/2821896.png", width=100)
    st.header("Panel de Control")

    st.success("Licencia Activa: Gemini 2.0 Flash")

    # Selector de modelo por si acaso (dejamos el 2.0 por defecto que es el rápido)
    modelo = st.selectbox(
        "Motor de IA:",
        ("gemini-flash-latest"),
        index=0
    )

    st.divider()
    st.info(
        "Instrucciones:\n1. Sube la foto.\n2. Verifica los datos.\n3. Guarda en la tabla.\n4. Descarga el Excel al final del turno.")

# --- ZONA PRINCIPAL ---
col_izq, col_der = st.columns([1, 1.5])

with col_izq:
    st.subheader("📸 1. Captura de Evidencia")
    foto = st.file_uploader("Sube la remisión o factura", type=['png', 'jpg', 'jpeg'])

    if foto is not None:
        image = Image.open(foto)
        st.image(image, caption='Documento cargado', use_container_width=True)
        # Botón grande y visible
        analizar = st.button('⚡ PROCESAR DOCUMENTO', type="primary", use_container_width=True)

# --- LÓGICA DE PROCESAMIENTO (Invisible para el usuario) ---
if foto is not None and analizar:
    with col_der:
        with st.spinner('⏳ Leyendo documento con Inteligencia Artificial...'):
            try:
                # 1. Convertir imagen para envío
                img_byte_arr = io.BytesIO()
                image.convert('RGB').save(img_byte_arr, format='JPEG')
                img_b64 = base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')

                # 2. Conexión Directa a Google (Sin librerías raras)
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={API_KEY}"

                # 3. Instrucciones para la IA (Prompt)
                payload = {
                    "contents": [{
                        "parts": [
                            {"text": """
                            Eres un asistente administrativo experto. Extrae los datos de esta remisión de almacén.

                            REGLAS DE EXTRACCIÓN:
                            1. ORDEN DE COMPRA: Busca "OC", "Folio", "Pedido". Si no existe, déjalo vacío.
                            2. PROVEEDOR: Nombre de la empresa emisora.
                            3. FECHA: Formato DD/MM/AAAA.
                            4. MONTOS: Extrae Subtotal, IVA y Total. Solo números.

                            Responde EXCLUSIVAMENTE con este JSON:
                            {
                                "orden_compra": "Texto",
                                "proveedor": "Texto",
                                "fecha": "Texto",
                                "subtotal": 0.0,
                                "iva": 0.0,
                                "total": 0.0
                            }
                            """},
                            {"inline_data": {
                                "mime_type": "image/jpeg",
                                "data": img_b64
                            }}
                        ]
                    }]
                }

                headers = {'Content-Type': 'application/json'}
                response = requests.post(url, headers=headers, json=payload)

                if response.status_code == 200:
                    resultado = response.json()
                    try:
                        # Limpieza de la respuesta
                        texto_ia = resultado['candidates'][0]['content']['parts'][0]['text']
                        clean_json = texto_ia.replace("```json", "").replace("```", "").strip()
                        datos = json.loads(clean_json)

                        st.session_state['datos_temp'] = datos
                        st.toast("✅ ¡Lectura Exitosa!", icon="🎉")
                    except Exception as e:
                        st.error("La IA leyó el documento pero falló el formato. Intenta de nuevo.")
                else:
                    st.error(f"Error de conexión: {response.status_code}")

            except Exception as e:
                st.error(f"Error técnico: {e}")

# --- SECCIÓN DE VERIFICACIÓN ---
with col_der:
    if 'datos_temp' in st.session_state:
        st.divider()
        st.subheader("📝 2. Verificación de Datos")

        with st.form("form_captura"):
            # Fila 1
            c1, c2 = st.columns(2)
            with c1:
                oc_val = st.session_state['datos_temp'].get("orden_compra", "")
                nuevo_oc = st.text_input("Orden de Compra / Folio", value=oc_val)
            with c2:
                prov_val = st.session_state['datos_temp'].get("proveedor", "")
                nuevo_prov = st.text_input("Proveedor", value=prov_val)

            # Fila 2 - Montos
            c3, c4, c5 = st.columns(3)


            # Función auxiliar para asegurar que sean números
            def to_float(x):
                try:
                    return float(x)
                except:
                    return 0.0


            sub_val = to_float(st.session_state['datos_temp'].get("subtotal", 0))
            iva_val = to_float(st.session_state['datos_temp'].get("iva", 0))
            total_val = to_float(st.session_state['datos_temp'].get("total", 0))

            with c3:
                nuevo_sub = st.number_input("Subtotal", value=sub_val)
            with c4:
                nuevo_iva = st.number_input("IVA", value=iva_val)
            with c5:
                nuevo_total = st.number_input("Total", value=total_val)

            # Fila 3 - Fecha
            fecha_val = st.session_state['datos_temp'].get("fecha", "")
            nueva_fecha = st.text_input("Fecha", value=fecha_val)

            # Botón de Guardar
            guardar = st.form_submit_button("💾 AGREGAR A LA TABLA", type="primary")

            if guardar:
                if 'lista_maestra' not in st.session_state:
                    st.session_state['lista_maestra'] = []

                # Guardamos en el orden exacto que pediste
                st.session_state['lista_maestra'].append({
                    "Orden de Compra": nuevo_oc,
                    "Proveedor": nuevo_prov,
                    "Subtotal": nuevo_sub,
                    "IVA": nuevo_iva,
                    "Total": nuevo_total,
                    "Fecha": nueva_fecha
                })
                st.success("Registro guardado correctamente.")
                # Opcional: Limpiar datos temporales
                del st.session_state['datos_temp']
                st.rerun()

# --- SECCIÓN DE REPORTE FINAL ---
if 'lista_maestra' in st.session_state and st.session_state['lista_maestra']:
    st.divider()
    st.subheader("📊 3. Reporte del Turno")

    # Crear DataFrame
    df = pd.DataFrame(st.session_state['lista_maestra'])

    # Forzar el orden de columnas
    cols = ["Orden de Compra", "Proveedor", "Subtotal", "IVA", "Total", "Fecha"]
    df = df.reindex(columns=cols)

    st.dataframe(df, use_container_width=True)

    col_d1, col_d2 = st.columns(2)

    with col_d1:
        # Descargar CSV
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 DESCARGAR EXCEL (CSV)",
            data=csv,
            file_name="reporte_almacen_decameron.csv",
            mime="text/csv",
            type="primary"
        )

    with col_d2:
        if st.button("🗑️ Borrar Todo (Iniciar Turno)"):
            del st.session_state['lista_maestra']
            st.rerun()