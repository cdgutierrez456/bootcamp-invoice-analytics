class DfOperatios:
    def __init__(self, df):
        self.df = df

    def calculate_stats(self):
        """Calcula métricas sobre total_pago agrupadas por moneda y estado."""
        df = self.df.copy()
        df["total_pago"] = df["total_pago"].astype(str).str.replace(",", ".").pipe(
            lambda s: __import__("pandas").to_numeric(s, errors="coerce")
        )

        resumen_general = {
            "total_facturas": len(df),
            "total_pago_suma": df["total_pago"].sum(),
            "total_pago_promedio": df["total_pago"].mean(),
            "total_pago_maximo": df["total_pago"].max(),
            "total_pago_minimo": df["total_pago"].min(),
        }

        por_moneda = (
            df.groupby("moneda")["total_pago"]
            .agg(facturas="count", suma="sum", promedio="mean")
            .reset_index()
        )

        por_estado = (
            df.groupby("estado")["total_pago"]
            .agg(facturas="count", suma="sum", promedio="mean")
            .reset_index()
        )

        print("\n===== RESUMEN GENERAL =====")
        for k, v in resumen_general.items():
            print(f"  {k}: {v:,.2f}" if isinstance(v, float) else f"  {k}: {v}")

        print("\n===== POR MONEDA =====")
        print(por_moneda.to_string(index=False))

        print("\n===== POR ESTADO =====")
        print(por_estado.to_string(index=False))

        return resumen_general, por_moneda, por_estado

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

