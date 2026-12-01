"""Metadatos de interacción; no se incorporan a las imágenes exportadas."""
import numpy as np
import pandas as pd
from grafico import BARRAS, CENTROS, recta_descriptiva


def datos_tooltips(fig, panel, fin, ajuste, grupo):
    ax = fig.axes[0]
    alto = fig.get_figheight()*72
    def punto(year, valor):
        x, y = ax.transData.transform((year, valor))*72/fig.dpi
        return float(x), float(alto-y)
    datos = []
    def agregar(serie, year, valor, nombre, extra="", x=None, elemento=None):
        if not np.isfinite(valor):
            return
        px, py = punto(year if x is None else x, valor)
        datos.append(dict(serie=serie, year=int(year), valor=float(valor), nombre=nombre,
                          unidad=ajuste["unidad"], porcentaje=ajuste.get("formato")=="porcentaje",
                          x=px, y=py, extra=extra, elemento=elemento))
    for futuro, grupo_barras in [(False,BARRAS[0]), (True,BARRAS[1])]:
        vista = panel.loc[fin+1:] if futuro else panel.loc[:fin]
        for (serie,columna,_,_), centro in zip(grupo_barras,CENTROS):
            nombre = {"bus":"Resultado BUS", "prevision":"Previsión BUS", "meta":"Meta", "limite":"Límite"}[columna]
            for year, valor in vista[columna].items():
                agregar(serie,year,valor,nombre,x=year+centro,elemento=f"serie-{serie}-barra-{year}")
    for year, fila in panel.loc[:fin].iterrows():
        agregar("benchmark",year,fila.benchmark,"Benchmark (mediana)",
                f"{int(fila.con_dato)} bibliotecas con dato; {int(fila.elegibles)} elegibles. BUS excluida.")
        lideres = grupo.loc[grupo.Anio.eq(year) & grupo.referencia.eq(True),"Biblioteca"].drop_duplicates().tolist() if grupo is not None else []
        if fila.bus_lider == True:
            lideres.append("Universidad de Sevilla (BUS)")
        agregar("reference",year,fila.referencia,"Referencia del grupo",
                "Instituciones: " + ("; ".join(lideres) if lideres else "identificación no disponible"))
    for serie, valores, nombre in [
        ("trend_historical",(panel.loc[:fin,"recta_ajustada"] if "recta_ajustada" in panel else recta_descriptiva(panel.loc[:fin,"bus"])),"Recta histórica descriptiva"),
        ("trend_future",(panel.loc[fin+1:,"prevision"] if "recta_ajustada" in panel else recta_descriptiva(panel.loc[fin+1:,"prevision"])),"Recta de previsiones"),
    ]:
        for year, valor in valores.items():
            agregar(serie,year,valor,nombre,"Regresión del histórico seleccionado; su prolongación determina la previsión anual.")
    for year, fila in panel.loc[fin+1:].iterrows():
        agregar("bus_forecast",year,fila.prevision,"Previsión BUS",x=year+CENTROS[0])
        if pd.notna(fila.prediccion_inferior_95):
            agregar("prediction_interval",year,fila.prediccion_inferior_95,"Intervalo de predicción 95 %",
                extra="Nivel nominal: 95 %.",
                elemento=f"serie-prediction_interval-{year}",x=year+CENTROS[0])
            datos[-1]["superior"] = float(fila.prediccion_superior_95)
            for columna, nombre in [("prediccion_inferior_95","Intervalo 95 % · inferior"),("prediccion_superior_95","Intervalo 95 % · superior")]:
                agregar("prediction_interval",year,fila[columna],nombre,x=year+CENTROS[0])
    return datos
