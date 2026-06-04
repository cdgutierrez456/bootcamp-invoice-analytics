import pandas as pd
import numpy as np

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
        df["total_pago"] = df["total_pago"].astype(str).str.replace(",", ".").pipe(
            lambda s: __import__("pandas").to_numeric(s, errors="coerce")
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

        print("\n===== RESUMEN GENERAL =====")
        for k, v in resumen_general.items():
            print(f"  {k}: {v:,.2f}" if isinstance(v, float) else f"  {k}: {v}")

        print("\n===== POR MONEDA =====")
        print(por_moneda.to_string(index=False))

        por_proveedor = (
            df.groupby("proveedor")["total_pago"]
            .agg(facturas="count", suma="sum", promedio="mean")
            .round(2)
            .sort_values("suma", ascending=False)
            .reset_index()
        )

        print("\n===== POR ESTADO =====")
        print(por_estado.to_string(index=False))

        print("\n===== POR PROVEEDOR =====")
        print(por_proveedor.to_string(index=False))

        return resumen_general, por_moneda, por_estado, por_proveedor

    def concentracion_gastos(self, top_n=3):
        """Mide la concentración de gastos por proveedor usando el índice
        de Herfindahl-Hirschman (HHI).

        HHI = sum(share_i^2), donde share_i es la proporción del gasto total
        del proveedor i. Va de 0 (gasto disperso) a 1 (un único proveedor).
        """
        df = self._df_numerico()

        if df.empty:
            print("\n===== CONCENTRACIÓN DE GASTOS =====")
            print("  Sin datos suficientes.")
            return None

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

        print("\n===== CONCENTRACIÓN DE GASTOS (HHI) =====")
        print(f"  HHI: {hhi:.4f}")
        print(f"  Top-{top_n} participación: {top_share:.2%}")
        print(f"  Diagnóstico: {alerta}")
        print("\n  Ranking de proveedores:")
        print(ranking.to_string(index=False))

        return {
            "hhi": round(hhi, 4),
            f"top_{top_n}_share": round(top_share, 4),
            "alerta": alerta,
            "ranking": ranking,
        }

    def tendencia_gastos(self, ventana=3):
        """Calcula la serie mensual de gasto, una media móvil y la pendiente
        de la tendencia (regresión lineal sobre el índice del mes).
        """
        df = self._df_numerico()
        df["fecha_factura"] = pd.to_datetime(
            df["fecha_factura"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["fecha_factura"])

        if df.empty:
            print("\n===== TENDENCIA DE GASTOS =====")
            print("  Sin fechas válidas para calcular tendencia.")
            return None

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

        print("\n===== TENDENCIA DE GASTOS (mensual) =====")
        print(serie.to_string(index=False))

        pendientes = {}
        for moneda, grupo in serie.groupby("moneda"):
            if len(grupo) < 2:
                continue
            x = np.arange(len(grupo))
            y = grupo["total_pago"].to_numpy()
            pendiente = float(np.polyfit(x, y, 1)[0])
            direccion = "creciente" if pendiente > 0 else "decreciente" if pendiente < 0 else "estable"
            pendientes[moneda] = {"pendiente": round(pendiente, 2), "direccion": direccion}
            print(f"  {moneda}: pendiente={pendiente:.2f} -> tendencia {direccion}")

        return {"serie": serie, "pendientes": pendientes}

    def predecir_gastos(self, horizonte=3):
        """Modelo predictivo mínimo: regresión lineal sobre la serie mensual
        de gasto (por moneda). Proyecta `horizonte` meses hacia adelante y
        reporta un MAPE simple (últimos meses como test si hay datos).
        """
        df = self._df_numerico()
        df["fecha_factura"] = pd.to_datetime(
            df["fecha_factura"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["fecha_factura"])

        if df.empty:
            print("\n===== MODELO PREDICTIVO =====")
            print("  Sin datos suficientes.")
            return None

        resultados = {}
        print("\n===== MODELO PREDICTIVO (regresión lineal mensual) =====")

        for moneda, grupo in df.groupby("moneda"):
            serie = (
                grupo.set_index("fecha_factura")["total_pago"]
                     .resample("MS").sum()
            )

            if len(serie) < 3:
                print(f"\n  [{moneda}] datos insuficientes ({len(serie)} meses).")
                continue

            x = np.arange(len(serie))
            y = serie.to_numpy()
            a, b = np.polyfit(x, y, 1)  # y = a*x + b

            # Backtest: último mes como test si hay >=4 puntos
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
                "fecha": fechas_futuras,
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

            print(f"\n  [{moneda}] modelo: y = {a:.2f}*x + {b:.2f}")
            if mape is not None:
                print(f"  MAPE backtest último mes: {mape:.2%} -> confianza {confianza}")
            else:
                print(f"  Confianza: {confianza} (pocos meses para backtest)")
            print(forecast.to_string(index=False))

            resultados[moneda] = {
                "coeficientes": {"pendiente": round(float(a), 2), "intercepto": round(float(b), 2)},
                "mape": round(mape, 4) if mape is not None else None,
                "confianza": confianza,
                "forecast": forecast,
            }

        return resultados

    def clean_df(self):
        '''Funcion para limpiar dataset'''
        df = self.df

        # Eliminar filas donde cualquier columna de texto contenga la palabra "error"
        mask = ~df.apply(
            lambda col: col.astype(str).str.contains("error", case=False, na=False)
        ).any(axis=1)

        df = df[mask].reset_index(drop=True)

        # Eliminar la columna llamada 'error' si existe
        df = df.drop(columns=["error"], errors="ignore")

        # Eliminar filas donde la primera columna es "error" y el resto son NaN/NULL
        if not df.empty:
            mask_error_filas = ~(
                (df.iloc[:, 0].astype(str).str.lower() == "error") &
                (df.iloc[:, 1:].isna().all(axis=1))
            )
            df = df[mask_error_filas].reset_index(drop=True)

        self.df = df
        return self.df

