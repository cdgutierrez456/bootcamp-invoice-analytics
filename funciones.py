import openai
import re
import fitz  # PyMuPDF
import base64
import pytesseract
from PIL import Image
from dotenv import load_dotenv
import os
import pandas as pd
from io import StringIO
from prompt import prompt

# Cargar variables de entorno desde el archivo .env
load_dotenv(".env")

# Obtener la clave de API de OpenAI desde las variables de entorno
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def extraer_texto_pdf(ruta_pdf):

    doc = fitz.open(ruta_pdf)  # Abrir PDF
    text = "\n".join([page.get_text("text") for page in doc])  # Extraer texto
    return text


def extraer_texto_imagen(ruta_imagen):
    """Extrae texto de una imagen usando OCR local (pytesseract).
    Si el OCR falla o no devuelve texto suficiente, recurre a la API de
    visión de OpenAI como último recurso."""

    texto = ""
    try:
        imagen = Image.open(ruta_imagen)
        texto = pytesseract.image_to_string(imagen, lang="spa+eng")
    except Exception as e:
        print(f"⚠️ OCR local no disponible o falló ({e}).")

    # Si el OCR no devolvió texto útil, usar OpenAI (visión) como último recurso
    if len(texto.strip()) < 20:
        print("🔁 OCR insuficiente, recurriendo a OpenAI (visión)...")
        texto = extraer_texto_imagen_openai(ruta_imagen)

    return texto


def extraer_texto_imagen_openai(ruta_imagen):
    """Último recurso: usa la API de visión de OpenAI para extraer el texto
    de una imagen cuando el OCR local no es suficiente."""

    cliente = openai.OpenAI(api_key=OPENAI_API_KEY)

    # Codificar la imagen en base64
    with open(ruta_imagen, "rb") as f:
        imagen_b64 = base64.b64encode(f.read()).decode("utf-8")

    # Detectar el tipo MIME a partir de la extensión
    extension = os.path.splitext(ruta_imagen)[1].lower().replace(".", "")
    mime = "jpeg" if extension in ("jpg", "jpeg") else extension

    respuesta = cliente.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Extrae TODO el texto visible de esta factura o comprobante tal como aparece, sin interpretarlo ni resumirlo.",
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/{mime};base64,{imagen_b64}"
                        },
                    },
                ],
            }
        ],
    )

    texto = ""
    if respuesta.choices[0].message.content:
        texto = respuesta.choices[0].message.content.strip()
    return texto


def estructurar_texto(texto):
    """Envía el texto a OpenAI y obtiene la respuesta estructurada en CSV,
    asegurando que solo devuelva datos válidos o 'error' en caso de problema."""

    cliente = openai.OpenAI(api_key=OPENAI_API_KEY)

    respuesta = cliente.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "Eres un experto en extracción de datos de facturas. Devuelve solo el CSV sin explicaciones ni mensajes adicionales. Si no puedes extraer datos, devuelve exactamente la palabra 'error' sin comillas.",
            },
            {
                "role": "user",
                "content": prompt + "\n Este es el texto a parsear:\n" + texto,
            },
        ],
    )

    csv_respuesta = ""
    if respuesta.choices[0].message.content:
        csv_respuesta = respuesta.choices[0].message.content.strip()
    return csv_respuesta


def csv_a_dataframe(csv):
    """Convierte el texto CSV en un DataFrame de pandas, asegurando que 'importe' sea numérico."""

    # Definir los tipos de datos para cada columna
    dtype_cols = {
        "fecha_factura": str,
        "numero_factura": str,
        "proveedor": str,
        "concepto": str,
        "total_pago": str,  # Se leerá primero como str para poder limpiar comas
        "estado": str,
        "moneda": str,
    }

    # Corregir filas donde el LLM usó un separador incorrecto (coma o "$")
    # antes de una palabra conocida de estado o moneda, en vez de ";".
    # Ej: "92909,pagado" → "92909;pagado"  |  "pagado$dolares" → "pagado;dolares"
    # No afecta a la coma decimal de total_pago (ej. "60,44") porque "44"
    # no es una palabra de estado/moneda.
    lineas_corregidas = []
    for linea in csv.splitlines():
        linea = re.sub(r"[,$]\s*(pagado|pendiente)\b", r";\1", linea, flags=re.IGNORECASE)
        linea = re.sub(r"[,$]\s*(pesos|dolares|euros)\b", r";\1", linea, flags=re.IGNORECASE)
        lineas_corregidas.append(linea)
    csv = "\n".join(lineas_corregidas)

    # Leer el CSV en un DataFrame con los tipos especificados
    df_temp = pd.read_csv(StringIO(csv), delimiter=";", dtype=dtype_cols)

    # Normalizar monedas: convertir cualquier variación a las 3 válidas
    # Mapeo de patrones comunes a las formas estándar
    def normalizar_moneda(valor):
        valor_lower = str(valor).lower().strip()
        if any(x in valor_lower for x in ["eur", "euro"]):
            return "euros"
        elif any(x in valor_lower for x in ["usd", "dolar", "americano"]):
            return "dolares"
        elif any(x in valor_lower for x in ["cop", "peso", "colombiano"]):
            return "pesos"
        else:
            return valor  # Mantener original si no encaja en ningún patrón

    if "moneda" in df_temp.columns:
        df_temp["moneda"] = df_temp["moneda"].apply(normalizar_moneda)

    return df_temp
