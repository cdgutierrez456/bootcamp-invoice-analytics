import funciones
import pandas as pd
import os
import random

from sqlalchemy import create_engine
from df_operations import DfOperatios

class ReadFiles:
    def __init__(self):
        pass

    def read_documents(self):
        # Crear un DataFrame vacío para almacenar todas las facturas
        df = pd.DataFrame()

        # Recorrer todas las carpetas dentro de la carpeta "facturas"
        for carpeta in sorted(os.listdir("./facturas")):
            ruta_carpeta = os.path.join("./facturas/", carpeta)

            if not os.path.isdir(ruta_carpeta):
                continue

            # Recorrer todos los archivos dentro de la carpeta
            for archivo in os.listdir(ruta_carpeta):
                ruta_archivo = os.path.join(ruta_carpeta, archivo)

                print(f"📄 Procesando factura: {ruta_archivo}")

                # Validar el tipo de archivo: PDF o imagen
                extension = os.path.splitext(ruta_archivo)[1].lower()

                if extension == ".pdf":
                    # Extraer texto del PDF (proceso normal)
                    texto_no_estructurado = funciones.extraer_texto_pdf(ruta_archivo)
                elif extension in (".png", ".jpg", ".jpeg"):
                    # Extraer texto de la imagen (OCR local, con OpenAI como respaldo)
                    texto_no_estructurado = funciones.extraer_texto_imagen(ruta_archivo)
                else:
                    print(f"⏭️ Formato no soportado, se omite: {ruta_archivo}")
                    continue

                # Estructurar el texto de la factura
                texto_estructurado = funciones.estructurar_texto(texto_no_estructurado)

                # Convertir texto estructurado en dataframe
                df_factura = funciones.csv_a_dataframe(texto_estructurado)

                # Anexar el dataframe de la factura al dataframe general
                df = pd.concat([df, df_factura], ignore_index=True)
            df_operations = DfOperatios(df)
            df_operations.calculate_stats()
            df_clean = df_operations.clean_df()
            print(f'\nDataframe\n: {df_clean}')

        # Guardar el DataFrame final en una bbdd sqlite
        # Crear una conexión a la base de datos SQLite
        id_db = round(random.random() * 1000)
        engine = create_engine(f"sqlite:///{id_db}-facturas.db")

        # # Guardar el DataFrame final en una bbdd sqlite, añadiendo los datos en lugar de reemplazarlos
        df.to_sql(f"{id_db}-facturas", engine, if_exists="append", index=False)

        # # Cerrar la conexión a la base de datos
        engine.dispose()

        print("Proceso de extracción y estructuración de facturas completado exitosamente.")
        print(f"Datos guardados en la base de datos '{id_db}-facturas'.")