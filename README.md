# 📊 Invoice Analytics - Análisis Inteligente de Facturas

Sistema automatizado para la extracción, estructuración y análisis de datos de facturas en formato PDF e imágenes. Utiliza inteligencia artificial (OpenAI) y procesamiento de datos (Pandas) para convertir documentos no estructurados en información analítica procesable.

---

## 🎯 Descripción General

**Invoice Analytics** es una solución empresarial que automatiza el procesamiento de facturas mediante:

- 🔍 **Extracción de texto inteligente** desde PDFs e imágenes (con OCR local y visión de OpenAI como respaldo)
- 🤖 **Estructuración con IA** usando GPT-4o-mini para convertir texto en datos estructurados
- 📈 **Análisis avanzado** incluyendo tendencias, concentración de gastos y predicciones
- 💾 **Almacenamiento persistente** en base de datos SQLite

### Casos de uso

| Caso de Uso | Descripción |
|-------------|-------------|
| **Auditoría financiera** | Analizar patrones de gasto y detectar anomalías |
| **Control presupuestario** | Generar reportes mensuales de gastos y tendencias |
| **Análisis de proveedores** | Identificar concentración de gastos y oportunidades de negociación |
| **Integración contable** | Automatizar la carga de datos en sistemas ERP |
| **Inteligencia de negocios** | Predecir gastos futuros basado en histórico |

---

## 📁 Estructura del Proyecto

```
bootcamp-invoice-analytics/
├── main.py                 # Punto de entrada principal
├── read_files.py          # Orquestador del flujo de procesamiento
├── funciones.py           # Funciones core de extracción y estructuración
├── df_operations.py       # Análisis y operaciones con DataFrames
├── prompt.py              # Prompt de instrucciones para GPT
├── facturas/              # Carpeta con facturas a procesar
│   ├── enero/
│   ├── febrero/
│   └── ...
├── .env                   # Variables de entorno (no versionado)
├── requirements.txt       # Dependencias del proyecto
└── *.db                   # Bases de datos SQLite generadas
```

### Descripción de archivos principales

#### `main.py`
Punto de entrada del programa. Inicializa la clase `ReadFiles` y dispara el procesamiento.

```python
from read_files import ReadFiles

if __name__ == '__main__':
    function_files = ReadFiles()
    function_files.read_documents()
```

---

#### `read_files.py` - Orquestador Principal
Controla el flujo completo de procesamiento de facturas.

**Funcionalidades:**
- Lee carpetas organizadas por período (enero, febrero, etc.)
- Valida tipos de archivo (PDF, PNG, JPG, JPEG)
- Extrae texto de cada documento
- Convierte texto en datos estructurados
- Realiza análisis estadísticos
- Guarda resultados en SQLite

**Método principal:**
```python
def read_documents(self):
    # 1. Itera carpetas de facturas
    # 2. Extrae texto (PDF o imagen)
    # 3. Estructura con IA
    # 4. Convierte a DataFrame
    # 5. Ejecuta análisis
    # 6. Guarda en BD
```

---

#### `funciones.py` - Funciones Core de Extracción
Implementa las funciones de bajo nivel para procesamiento de documentos.

**Funciones principales:**

| Función | Entrada | Salida | Caso de Uso |
|---------|---------|--------|-----------|
| `extraer_texto_pdf()` | Ruta PDF | Texto sin formato | Procesar facturas en PDF |
| `extraer_texto_imagen()` | Ruta imagen | Texto OCR | Procesar facturas fotográficas |
| `extraer_texto_imagen_openai()` | Ruta imagen | Texto via Vision API | Fallback cuando OCR falla |
| `estructurar_texto()` | Texto sin formato | CSV estructurado | Convertir texto en datos |
| `csv_a_dataframe()` | String CSV | DataFrame Pandas | Normalizar y validar datos |

**Detalles técnicos:**

```python
extraer_texto_pdf(ruta_pdf)
├─ Usa PyMuPDF (fitz) para lectura
└─ Extrae todo el texto de todas las páginas

extraer_texto_imagen(ruta_imagen)
├─ Intenta OCR local con pytesseract
├─ Si falla o es insuficiente → usa OpenAI Vision
└─ Devuelve texto en español/inglés

estructurar_texto(texto)
├─ Envía al modelo GPT-4o-mini con prompt especializado
├─ Asegura salida en formato CSV
└─ Valida que sea correcta o devuelve "error"

csv_a_dataframe(csv_string)
├─ Limpia errores de separadores (`,` vs `;`)
├─ Normaliza valores de moneda (EUR→euros, USD→dolares, etc)
├─ Convierte a tipos de datos apropiados
└─ Filtra filas inválidas
```

---

#### `prompt.py` - Instrucciones para IA
Define el prompt que recibe GPT-4o-mini para estructurar facturas.

**Campos extraídos:**
- `fecha_factura`: Convertida a formato dd/mm/aaaa
- `numero_factura`: Identificador único
- `proveedor`: Nombre de empresa (minúsculas, sin puntuación)
- `concepto`: Descripción del producto/servicio (mayúsculas)
- `total_pago`: Monto numérico sin símbolos de moneda
- `estado`: "pagado" o "pendiente"
- `moneda`: Normalizada a "euros", "dolares" o "pesos"

**Restricciones importantes:**
- ✅ Solo acepta 3 valores de moneda: "euros", "dolares", "pesos"
- ✅ Devuelve "error" si no puede extraer datos
- ✅ Formato CSV con punto-y-coma (;) como separador

---

#### `df_operations.py` - Análisis y Operaciones con Datos
Clase que realiza análisis estadísticos, predictivos y operaciones de limpieza.

**Métodos principales:**

| Método | Descripción | Salida |
|--------|-------------|--------|
| `calculate_stats()` | Calcula métricas por moneda y estado | Resumen, por moneda, por estado, por proveedor |
| `concentracion_gastos()` | Índice HHI de dependencia de proveedores | HHI, Top-N %, Diagnóstico |
| `tendencia_gastos()` | Series mensual con media móvil y pendiente | Tabla de tendencias, pendientes por moneda |
| `predecir_gastos()` | Modelo de regresión lineal para 3 meses | Forecast con confianza (MAPE) |
| `clean_df()` | Elimina errores y filas inválidas | DataFrame limpio |

**Ejemplo de uso:**
```python
df_ops = DfOperatios(df)
df_ops.calculate_stats()  # Imprime resumen general
df_ops.concentracion_gastos(top_n=3)  # Analiza concentración
df_ops.tendencia_gastos(ventana=3)  # Calcula tendencias
df_ops.predecir_gastos(horizonte=3)  # Predice 3 meses
df_clean = df_ops.clean_df()  # Limpia el DataFrame
```

---

## 🚀 Instalación y Configuración

### Requisitos previos
- Python 3.8+
- Tesseract OCR (para OCR local)
- Clave de API de OpenAI

### Instalación

1. **Clonar o descargar el proyecto**
   ```bash
   cd bootcamp-invoice-analytics
   ```

2. **Crear entorno virtual**
   ```bash
   python -m venv venv
   source venv/bin/activate  # En Windows: venv\Scripts\activate
   ```

3. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

4. **Instalar Tesseract OCR** (opcional, pero recomendado)
   - **macOS:** `brew install tesseract`
   - **Ubuntu/Debian:** `sudo apt-get install tesseract-ocr`
   - **Windows:** Descargar desde https://github.com/UB-Mannheim/tesseract/wiki

5. **Configurar variables de entorno**
   ```bash
   # Crear archivo .env en la raíz del proyecto
   echo "OPENAI_API_KEY=tu_clave_api_aqui" > .env
   ```

6. **Organizar facturas**
   ```bash
   mkdir -p facturas/enero
   mkdir -p facturas/febrero
   # Copiar PDFs e imágenes en las carpetas correspondientes
   ```

---

## 📊 Flujo de Ejecución

```
┌─ main.py
│  └─ ReadFiles.read_documents()
│     ├─ Lee carpetas: facturas/enero, facturas/febrero, ...
│     │
│     ├─ Para cada archivo (.pdf, .jpg, .png):
│     │  ├─ extraer_texto_pdf() o extraer_texto_imagen()
│     │  ├─ estructurar_texto() → CSV
│     │  └─ csv_a_dataframe() → DataFrame
│     │
│     ├─ Concatena todos los DataFrames
│     │
│     ├─ DfOperatios.calculate_stats()    ← Resumen general
│     ├─ DfOperatios.concentracion_gastos() ← Análisis HHI
│     ├─ DfOperatios.tendencia_gastos()   ← Series temporal
│     ├─ DfOperatios.predecir_gastos()    ← Forecast
│     │
│     └─ Guarda en SQLite: {id}-facturas.db
         └─ Tabla: {id}-facturas
```

---

## 💾 Estructura de Datos

### DataFrame principal

| Campo | Tipo | Ejemplo |
|-------|------|---------|
| `fecha_factura` | str | "10/01/2024" |
| `numero_factura` | str | "567568587120250430152013_1" |
| `proveedor` | str | "openai llc" |
| `concepto` | str | "CHATGPT PLUS SUBSCRIPTION" |
| `total_pago` | str/float | "20" o "1234.56" |
| `estado` | str | "pagado" o "pendiente" |
| `moneda` | str | "euros", "dolares" o "pesos" |

### Base de datos SQLite

```sql
-- Tabla generada: {id}-facturas
CREATE TABLE "{id}-facturas" (
    fecha_factura TEXT,
    numero_factura TEXT,
    proveedor TEXT,
    concepto TEXT,
    total_pago REAL,
    estado TEXT,
    moneda TEXT
);
```

---

## 📈 Análisis Disponibles

### 1. Resumen General
```
===== RESUMEN GENERAL =====
  total_facturas: 45
  suma_pesos: 12,345,678.90
  promedio_pesos: 274,348.42
  suma_dolares: 5,432.10
  promedio_dolares: 543.21
```

**Caso de uso:** Visión rápida de volumen y monto total de gastos.

---

### 2. Concentración de Gastos (HHI)
```
===== CONCENTRACIÓN DE GASTOS (HHI) =====
  HHI: 0.3421
  Top-3 participación: 65.23%
  Diagnóstico: ALTA concentración — fuerte dependencia de pocos proveedores
  
  Ranking de proveedores:
  proveedor              gasto  participacion
  Amazon                 50000         0.4521
  Google Cloud            25000         0.2260
  Microsoft              15000         0.1356
```

**Interpretación HHI:**
- **0.00-0.15:** Cartera diversificada (bajo riesgo)
- **0.15-0.25:** Concentración moderada
- **0.25-1.00:** ALTA concentración (alto riesgo de dependencia)

**Caso de uso:** Identificar proveedores clave y riesgos de concentración.

---

### 3. Tendencia de Gastos
```
===== TENDENCIA DE GASTOS (mensual) =====
fecha_factura  moneda    total_pago  media_movil  variacion_pct
2024-01-01     pesos     1,234,567   1,234,567    NaN
2024-02-01     pesos     1,456,789   1,345,678    0.1802
2024-03-01     pesos     1,345,678   1,379,011    -0.0762

  pesos: pendiente=15342.50 -> tendencia creciente
  dolares: pendiente=-245.67 -> tendencia decreciente
```

**Caso de uso:** Detectar si los gastos aumentan o disminuyen mes a mes.

---

### 4. Modelo Predictivo
```
===== MODELO PREDICTIVO (regresión lineal mensual) =====

  [pesos] modelo: y = 15342.50*x + 1234567.89
  MAPE backtest último mes: 8.34% -> confianza alta
  
  fecha       prediccion
  2024-04-01  1,876,543.21
  2024-05-01  1,891,885.71
  2024-06-01  1,907,228.21

  [dolares] datos insuficientes (2 meses).
```

**Confianza:**
- **MAPE < 15%:** Alta precisión
- **MAPE 15-30%:** Precisión media
- **MAPE > 30%:** Baja precisión

**Caso de uso:** Presupuestar gastos futuros con estimaciones confiables.

---

## 🔧 Configuración Avanzada

### Cambiar modelo de IA
En `funciones.py`, línea 61:
```python
respuesta = cliente.chat.completions.create(
    model="gpt-4o-mini",  # ← Cambiar aquí
    messages=[...]
)
```

Opciones: `gpt-4o-mini`, `gpt-4-turbo`, `gpt-3.5-turbo`

### Ajustar ventana de media móvil
En `df_operations.py`:
```python
df_ops.tendencia_gastos(ventana=5)  # Default: 3 meses
```

### Cambiar horizonte de predicción
En `df_operations.py`:
```python
df_ops.predecir_gastos(horizonte=6)  # Default: 3 meses
```

---

## 🐛 Solución de Problemas

| Problema | Causa | Solución |
|----------|-------|----------|
| `OPENAI_API_KEY not found` | No hay `.env` configurado | Crear `.env` con tu API key |
| `ModuleNotFoundError: pytesseract` | Tesseract no instalado | `pip install pytesseract` |
| `OCR insuficiente, recurriendo a OpenAI` | Tesseract no disponible | Instalar Tesseract o usar OpenAI directamente |
| `Error procesando archivo` | Archivo corrupto o formato inválido | Revisar archivo, puede no ser factura válida |
| `El modelo no pudo estructurar` | Texto ilegible o no es factura | Usar imagen de mejor calidad o revisar formato |
| `Sin datos suficientes` | Menos de 3 puntos en tendencia | Agregar más facturas para análisis |

---

## 📦 Dependencias Principales

```
pandas>=1.5.0           # Manipulación de datos
numpy>=1.24.0           # Operaciones numéricas
openai>=1.0.0           # API de OpenAI
pymupdf>=1.23.0         # Lectura de PDFs
pytesseract>=0.3.10     # OCR local
pillow>=10.0.0          # Procesamiento de imágenes
python-dotenv>=1.0.0    # Gestión de variables de entorno
sqlalchemy>=2.0.0       # ORM para bases de datos
```

---

## 🎯 Próximos Pasos Recomendados

1. **Mejorar OCR:** Implementar preprocesamiento de imágenes (rotación, contraste)
2. **Validación:** Agregar reglas de negocio para detectar facturas fraudulentas
3. **Múltiples monedas:** Agregar conversión automática de tasas de cambio
4. **API REST:** Crear endpoints para integración con otros sistemas
5. **Visualizaciones:** Generar gráficos con Matplotlib o Plotly
6. **Paralelización:** Procesar múltiples archivos simultáneamente

---

## 📝 Licencia

Proyecto educativo bootcamp.

---

## 👨‍💻 Autor

Desarrollado como parte del bootcamp de análisis de datos y procesamiento inteligente de documentos.
