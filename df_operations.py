class DfOperatios:
    def __init__(self, df):
        self.df = df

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

        self.df = df
        return self.df

