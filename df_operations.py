import pandas as pd
import numpy as np

def _convert_numpy_types(obj):
    """Convierte recursivamente tipos de NumPy a tipos Python nativos."""
    if isinstance(obj, (np.integer, np.floating)):
        if isinstance(obj, np.floating):
            val = float(obj)
            return None if (np.isnan(val) or np.isinf(val)) else val
        return int(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {k: _convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_convert_numpy_types(item) for item in obj]
    elif isinstance(obj, pd.Timestamp):
        return str(obj)
    elif isinstance(obj, float):
        return None if (np.isnan(obj) or np.isinf(obj)) else obj
    return obj

class DfOperatios:
    def __init__(self, df):
        self.df = df

    def _df_numerico(self):
        """Devuelve una copia del df con total_pago como número."""
        df = self.df.copy()
        df["total_pago"] = pd.to_numeric(
            df["total_pago"].astype(str).str.replace(",", "."), errors="coerce"
        )
        return df.dropna(subset=["total_pago"])

    def calculate_stats(self):
        """Calcula métricas sobre total_pago agrupadas por moneda y estado."""
        df = self.df.copy()
        df["total_pago"] = pd.to_numeric(
            df["total_pago"].astype(str).str.replace(",", "."), errors="coerce"
        )

        def stats_moneda(moneda):
            subset = df[df["moneda"] == moneda]["total_pago"]
            return {
                f"suma_{moneda}": round(subset.sum(), 2),
                f"promedio_{moneda}": round(subset.mean(), 2) if not subset.empty else 0,
                f"maximo_{moneda}": round(subset.max(), 2) if not subset.empty else 0,
                f"minimo_{moneda}": round(subset.min(), 2) if not subset.empty else 0,
            }

        resumen_general = {
            "total_facturas": len(df),
            **stats_moneda("pesos"),
            **stats_moneda("dolares"),
            **stats_moneda("euros"),
        }

        por_moneda = (
            df.groupby("moneda")["total_pago"]
            .agg(facturas="count", suma="sum", promedio="mean")
            .round(2)
            .reset_index()
        )

        por_estado = (
            df.groupby("estado")["total_pago"]
            .agg(facturas="count", suma="sum", promedio="mean")
            .round(2)
            .reset_index()
        )

        por_proveedor = (
            df.groupby("proveedor")["total_pago"]
            .agg(facturas="count", suma="sum", promedio="mean")
            .round(2)
            .sort_values("suma", ascending=False)
            .reset_index()
        )

        return {
            "resumen_general": resumen_general,
            "por_moneda": por_moneda.to_dict(orient="records"),
            "por_estado": por_estado.to_dict(orient="records"),
            "por_proveedor": por_proveedor.to_dict(orient="records"),
        }

    def concentracion_gastos(self, top_n=3):
        """Mide la concentración de gastos por proveedor usando HHI."""
        df = self._df_numerico()

        if df.empty:
            return {"mensaje": "Sin datos suficientes."}

        gasto = df.groupby("proveedor")["total_pago"].sum().sort_values(ascending=False)
        total = gasto.sum()
        share = gasto / total

        hhi = float((share ** 2).sum())
        top_share = float(share.head(top_n).sum())

        if hhi > 0.25:
            alerta = "ALTA concentración — fuerte dependencia de pocos proveedores"
        elif hhi > 0.15:
            alerta = "Concentración moderada"
        else:
            alerta = "Cartera diversificada"

        ranking = (
            pd.DataFrame({"gasto": gasto.round(2), "participacion": share.round(4)})
            .reset_index()
        )

        return {
            "hhi": round(hhi, 4),
            f"top_{top_n}_share": round(top_share, 4),
            "alerta": alerta,
            "ranking": ranking.to_dict(orient="records"),
        }

    def tendencia_gastos(self, ventana=3):
        """Calcula la serie mensual de gasto, media móvil y pendiente."""
        df = self._df_numerico()
        df["fecha_factura"] = pd.to_datetime(
            df["fecha_factura"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["fecha_factura"])

        if df.empty:
            return {"mensaje": "Sin fechas válidas para calcular tendencia."}

        serie = (
            df.set_index("fecha_factura")
              .groupby("moneda")["total_pago"]
              .resample("MS").sum()
              .reset_index()
        )
        serie["media_movil"] = serie.groupby("moneda")["total_pago"].transform(
            lambda s: s.rolling(ventana, min_periods=1).mean().round(2)
        )
        serie["variacion_pct"] = (
            serie.groupby("moneda")["total_pago"].pct_change().round(4)
        )
        serie["fecha_factura"] = serie["fecha_factura"].dt.strftime("%Y-%m-%d")

        pendientes = {}
        for moneda, grupo in serie.groupby("moneda"):
            if len(grupo) < 2:
                continue
            x = np.arange(len(grupo))
            y = grupo["total_pago"].to_numpy()
            pendiente = float(np.polyfit(x, y, 1)[0])
            direccion = "creciente" if pendiente > 0 else "decreciente" if pendiente < 0 else "estable"
            pendientes[moneda] = {"pendiente": round(pendiente, 2), "direccion": direccion}

        return {
            "serie": serie.to_dict(orient="records"),
            "pendientes": pendientes,
        }

    def predecir_gastos(self, horizonte=3):
        """Modelo predictivo mínimo: regresión lineal sobre la serie mensual."""
        df = self._df_numerico()
        df["fecha_factura"] = pd.to_datetime(
            df["fecha_factura"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["fecha_factura"])

        if df.empty:
            return {"mensaje": "Sin datos suficientes."}

        resultados = {}

        for moneda, grupo in df.groupby("moneda"):
            serie = (
                grupo.set_index("fecha_factura")["total_pago"]
                     .resample("MS").sum()
            )

            if len(serie) < 3:
                resultados[moneda] = {"mensaje": f"datos insuficientes ({len(serie)} meses)."}
                continue

            x = np.arange(len(serie))
            y = serie.to_numpy()
            a, b = np.polyfit(x, y, 1)

            mape = None
            if len(serie) >= 4:
                a_t, b_t = np.polyfit(x[:-1], y[:-1], 1)
                pred_test = a_t * x[-1] + b_t
                real = y[-1]
                if real != 0:
                    mape = abs(real - pred_test) / abs(real)

            futuro_x = np.arange(len(serie), len(serie) + horizonte)
            pred = a * futuro_x + b
            fechas_futuras = pd.date_range(
                serie.index[-1] + pd.offsets.MonthBegin(1),
                periods=horizonte, freq="MS"
            )
            forecast = pd.DataFrame({
                "fecha": fechas_futuras.strftime("%Y-%m-%d"),
                "prediccion": pred.round(2),
            })

            if mape is None:
                confianza = "no evaluable"
            elif mape < 0.15:
                confianza = "alta"
            elif mape < 0.30:
                confianza = "media"
            else:
                confianza = "baja"

            resultados[moneda] = {
                "coeficientes": {"pendiente": round(float(a), 2), "intercepto": round(float(b), 2)},
                "mape": round(mape, 4) if mape is not None else None,
                "confianza": confianza,
                "forecast": forecast.to_dict(orient="records"),
            }

        return resultados

    def clean_df(self):
        '''Funcion para limpiar dataset'''
        df = self.df

        mask = ~df.apply(
            lambda col: col.astype(str).str.contains("error", case=False, na=False)
        ).any(axis=1)

        df = df[mask].reset_index(drop=True)

        df = df.drop(columns=["error"], errors="ignore")

        if not df.empty:
            mask_error_filas = ~(
                (df.iloc[:, 0].astype(str).str.lower() == "error") &
                (df.iloc[:, 1:].isna().all(axis=1))
            )
            df = df[mask_error_filas].reset_index(drop=True)

        self.df = df
        return self.df
