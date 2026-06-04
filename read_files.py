import funciones
import pandas as pd
import os

from df_operations import DfOperatios, _convert_numpy_types


class ReadFiles:
    def __init__(self, uploads_dir="./facturas/uploads"):
        self.uploads_dir = uploads_dir

    def read_documents(self):
        df = pd.DataFrame()
        exitosos = 0
        fallidos = []

        if not os.path.isdir(self.uploads_dir):
            return {
                "alerta": "No hay documentos cargados. Sube facturas antes de ejecutar el procesamiento.",
            }

        archivos = [
            f for f in os.listdir(self.uploads_dir)
            if os.path.isfile(os.path.join(self.uploads_dir, f))
            and os.path.splitext(f)[1].lower() in (".pdf", ".png", ".jpg", ".jpeg")
        ]

        if not archivos:
            return {
                "alerta": "No hay documentos cargados. Sube facturas antes de ejecutar el procesamiento.",
            }

        for archivo in sorted(archivos):
            ruta_archivo = os.path.join(self.uploads_dir, archivo)
            extension = os.path.splitext(ruta_archivo)[1].lower()

            try:
                if extension == ".pdf":
                    texto_no_estructurado = funciones.extraer_texto_pdf(ruta_archivo)
                else:
                    texto_no_estructurado = funciones.extraer_texto_imagen(ruta_archivo)

                texto_estructurado = funciones.estructurar_texto(texto_no_estructurado)

                if texto_estructurado.strip().lower() == "error":
                    raise ValueError("El modelo no pudo estructurar el contenido.")

                df_factura = funciones.csv_a_dataframe(texto_estructurado)
                df = pd.concat([df, df_factura], ignore_index=True)
                exitosos += 1

            except Exception as e:
                fallidos.append({"archivo": archivo, "error": str(e)})

        df_operations = DfOperatios(df)
        stats = df_operations.calculate_stats()
        df_clean = df_operations.clean_df()
        concentracion = df_operations.concentracion_gastos()
        tendencia = df_operations.tendencia_gastos()
        prediccion = df_operations.predecir_gastos()

        resultado = {
            "procesamiento": {
                "exitosos": exitosos,
                "fallidos": fallidos,
                "total_archivos": len(archivos),
            },
            "facturas": df_clean.to_dict(orient="records"),
            "estadisticas": stats,
            "concentracion_gastos": concentracion,
            "tendencia_gastos": tendencia,
            "prediccion_gastos": prediccion,
        }

        return _convert_numpy_types(resultado)
