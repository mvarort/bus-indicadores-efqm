"""Contrastes independientes del cálculo principal contra los CSV originales."""
import csv
from copy import deepcopy
import json
import os
import statistics
import unittest
from pathlib import Path
from urllib.request import urlopen

from matplotlib.colors import to_rgba
import numpy as np
import pandas as pd
import statsmodels.api as sm
from PIL import Image

from datos import ID, preparar
from intervalos import intervalo
from grafico import ALFA_BANDA, AZUL, BENCHMARK, BUS, CONTROLES, LIMITE, META, REFERENCIA, grafico, numero


class Indicadores(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(Path("indicadores.json").read_text())
        cls.distribucion = Path("site/NPRESTDOMIC")
        cls.serie = pd.read_csv(cls.distribucion / "serie.csv", index_col="Anio", sep=";", decimal=",")
        cls.grupo = pd.read_csv(cls.distribucion / "grupo.csv", sep=";", decimal=",",
                               dtype={"Codigo_Biblioteca_REBIUN": str})
        base = f"https://raw.githubusercontent.com/mvarort/datos-rebiun/{cls.config['revision']}/data"

        def filas(nombre):
            local = os.getenv("REBIUN_DATOS")
            if local:
                contenido = (Path(local) / nombre).read_text(encoding="utf-8-sig")
            else:
                with urlopen(f"{base}/{nombre}", timeout=30) as response:
                    contenido = response.read().decode("utf-8-sig")
            return list(csv.DictReader(contenido.splitlines(), delimiter=";"))

        cls.presenciales = {r["Codigo_Biblioteca_REBIUN"] for r in filas("bibliotecas_rebiun.csv")
                            if r["Modalidad"] == "Presencial"}
        cls.original = {(int(r["Anio"]), r["Codigo_Biblioteca_REBIUN"], r["Codigo_Tecnico"]): float(r["Valor"])
                        for r in filas("rebiun_real.csv")
                        if r["Codigo_Tecnico"] in {"NPRESTDOMIC", "NUSUARIOPROP", "NMONPAGOLIC", "NPUESTOSLECT",
                                                  "GASTOINFOELECT", "GASTORECINFO"} and r["Valor"]}

    def test_contraste_de_todos_los_anios(self):
        for year in range(2016, 2026):
            with self.subTest(year=year):
                ids = {centro for centro in self.presenciales - {"67"}
                       if self.original.get((year, centro, "NUSUARIOPROP"), 0) > 40000}
                datos = {centro: self.original[(year, centro, "NPRESTDOMIC")] for centro in ids
                         if (year, centro, "NPRESTDOMIC") in self.original}
                grupo = self.grupo[self.grupo.Anio.eq(year)]
                self.assertEqual(set(grupo.Codigo_Biblioteca_REBIUN), ids)
                row = self.serie.loc[year]
                mejor = max(row.bus, *datos.values())
                self.assertEqual(set(grupo.loc[grupo.referencia, "Codigo_Biblioteca_REBIUN"]),
                                 {centro for centro, val in datos.items() if val == mejor})
                self.assertEqual(row.bus, self.original[(year, "67", "NPRESTDOMIC")])
                self.assertEqual(row.elegibles, len(ids))
                self.assertEqual(row.con_dato, len(datos))
                self.assertEqual(row.benchmark, statistics.median(datos.values()))
                self.assertEqual(row.referencia, mejor)
                self.assertEqual(row.bus_lider, row.bus == mejor)

    def test_polaridad_decreciente(self):
        config = deepcopy(self.config)
        config["indicadores"]["NPRESTDOMIC"].update(mejor="min", polaridad="decreciente")
        datos = pd.DataFrame(
            [(year, centro, codigo, valor) for (year, centro, codigo), valor in self.original.items()
             if centro in self.presenciales],
            columns=["Anio", ID, "Codigo_Tecnico", "Valor"],
        )
        centros = pd.DataFrame([(centro, centro, "Presencial") for centro in sorted(self.presenciales)],
                               columns=[ID, "Biblioteca", "Modalidad"])
        calculado, miembros = preparar(datos, centros, config, "NPRESTDOMIC")
        for year, fila in calculado.iterrows():
            datos_anuales = miembros.loc[miembros.Anio.eq(year)]
            self.assertEqual(fila.referencia, min(fila.bus, datos_anuales.NPRESTDOMIC.min()))
            self.assertLessEqual(fila.referencia, fila.benchmark)
            self.assertEqual(fila.benchmark, self.serie.loc[year, "benchmark"])
            self.assertTrue(datos_anuales.loc[datos_anuales.referencia, "NPRESTDOMIC"].eq(fila.referencia).all())
        ajuste = config["indicadores"]["NPRESTDOMIC"]
        panel = self.serie.copy()
        panel[["referencia", "bus_lider"]] = calculado[["referencia", "bus_lider"]]
        fig = grafico(panel, 2025, ajuste["titulo"], ajuste["subtitulo"], "Préstamos",
                      "Media móvil de 3 años", True)
        referencia = next(a for a in fig.axes[0].lines if a.get_gid()=="serie-reference-historico")
        np.testing.assert_array_equal(referencia.get_ydata(), calculado.referencia)
        self.assertEqual(referencia.get_marker(), "^")
        self.assertEqual(len(fig.axes[0].collections), 0)

    def test_previsiones_todos_indicadores_y_ventanas(self):
        from regresion_comun import ajustar
        for codigo, ajuste in self.config['indicadores'].items():
            carpeta=Path('site')/codigo
            for inicial,final in [(2016,2025),(2022,2025),(2016,2020),(2025,2025)]:
                for h in (3,5):
                    sufijo='' if h==3 else '-5'
                    nombre=f'serie{sufijo}.csv' if (inicial,final)==(2016,2025) else f'serie-{inicial}-{final}{sufijo}.csv'
                    panel=pd.read_csv(carpeta/nombre,index_col='Anio',sep=';',decimal=',')
                    calculo,meta=ajustar(panel.loc[:final,'bus'],h,ajuste['limites_naturales'])
                    self.assertEqual(list(panel.index),list(range(inicial,final+h+1)))
                    self.assertTrue(panel.loc[final+1:,'bus'].isna().all())
                    np.testing.assert_allclose(panel.prevision,calculo.prevision,equal_nan=True)
                    if final>inicial:
                        modelo=sm.OLS(panel.loc[:final,'bus'],sm.add_constant(np.arange(final-inicial+1))).fit()
                        independiente=modelo.predict(sm.add_constant(np.arange(final-inicial+1+h)))
                        np.testing.assert_allclose(panel.recta_ajustada,independiente,rtol=1e-10)
                    for col,key in [('meta','metas'),('limite','limites')]:
                        np.testing.assert_allclose(panel[col],[ajuste[key][str(a)] for a in panel.index])

    def test_separacion_grafica_mismo_ajuste_y_marcadores(self):
        ajuste=self.config['indicadores']['NPRESTDOMIC']
        fig=grafico(self.serie,2025,ajuste['titulo'],'','Préstamos','Regresión',True)
        lineas={a.get_gid():a for a in fig.axes[0].lines}
        hist=lineas['serie-trend_historical-linea'];fut=lineas['serie-trend_future-linea']
        self.assertEqual(hist.get_xdata()[-1],2025)
        self.assertEqual(fut.get_xdata()[0],2026)
        pendiente=self.serie.loc[2026,'recta_ajustada']-self.serie.loc[2025,'recta_ajustada']
        self.assertAlmostEqual(fut.get_ydata()[0]-hist.get_ydata()[-1],pendiente)
        self.assertEqual(lineas['serie-benchmark-historico'].get_marker(),'s')
        self.assertEqual(lineas['serie-reference-historico'].get_marker(),'^')
        self.assertTrue(any('dos tramos separados' in t.get_text() for t in fig.texts))

    def test_historico_y_planificacion_intactos_contra_instantanea(self):
        for codigo in self.config['indicadores']:
            antiguo=pd.read_csv(Path('historial/2026-12-01-prevision-independiente/site')/codigo/'serie-5.csv',index_col='Anio',sep=';',decimal=',')
            nuevo=pd.read_csv(Path('site')/codigo/'serie-5.csv',index_col='Anio',sep=';',decimal=',')
            for col in ['bus','benchmark','referencia','elegibles','con_dato']:
                np.testing.assert_allclose(antiguo.loc[:2025,col],nuevo.loc[:2025,col],equal_nan=True)
            for col in ['meta','limite']:
                np.testing.assert_allclose(antiguo[col],nuevo[col])

    def test_440_vistas_y_exportaciones(self):
        for codigo in self.config['indicadores']:
            carpeta=Path('site')/codigo
            for inicial in range(2016,2026):
                for final in range(inicial,2026):
                    for h in (3,5):
                        if (inicial,final)==(2016,2025):nombre='index.html' if h==3 else '5.html'
                        else:nombre=f'historico-{inicial}-{final}'+('' if h==3 else '-5')+'.html'
                        html=(carpeta/nombre).read_text(encoding='utf-8')
                        self.assertIn(f'{final+1}–{final+h}',html)
                        self.assertNotIn('>nan<',html.lower())
            for sufijo in ('','-5'):
                png=carpeta/f'grafica{sufijo}.png'
                self.assertLessEqual(png.stat().st_size,4450000)
                with Image.open(png) as im:self.assertGreaterEqual(im.width,2500)

    def test_formula_sin_denominador_valido(self):
        config = deepcopy(self.config)
        config["inicio"] = config["fin"] = 2025
        codigo = "USUARIOS_POR_PUESTO"
        datos = pd.DataFrame([
            (2025, "67", "NUSUARIOPROP", 50000), (2025, "67", "NPUESTOSLECT", 5000),
            (2025, "01", "NUSUARIOPROP", 45000), (2025, "01", "NPUESTOSLECT", 0),
            (2025, "02", "NUSUARIOPROP", 46000),
            (2025, "03", "NUSUARIOPROP", 48000), (2025, "03", "NPUESTOSLECT", 4800),
        ], columns=["Anio", ID, "Codigo_Tecnico", "Valor"])
        centros = pd.DataFrame([(centro, centro, "Presencial") for centro in ["67", "01", "02", "03"]],
                               columns=[ID, "Biblioteca", "Modalidad"])
        serie, miembros = preparar(datos, centros, config, codigo)
        self.assertEqual(serie.loc[2025, "elegibles"], 3)
        self.assertEqual(serie.loc[2025, "con_dato"], 1)
        self.assertEqual(serie.loc[2025, "benchmark"], 10)
        self.assertEqual(serie.loc[2025, "referencia"], 10)
        self.assertTrue(serie.loc[2025, "bus_lider"])
        self.assertTrue(miembros.set_index(ID).loc["03", "referencia"])
        self.assertTrue(miembros.set_index(ID).loc[["01", "02"], codigo].isna().all())


    def test_tooltips_y_exportacion(self):
        import re
        for codigo in self.config["indicadores"]:
            carpeta = self.distribucion.parent/codigo
            html=(carpeta/"index.html").read_text(encoding="utf-8")
            metadatos=json.loads(re.search(r'<script id="geometria" type="application/json">(.*?)</script>',html).group(1))
            tips=metadatos["tooltips"]
            serie=pd.read_csv(carpeta/"serie.csv",index_col="Anio",sep=";",decimal=",")
            for year in range(2016,2026):
                benchmark=next(t for t in tips if t["serie"]=="benchmark" and t["year"]==year)
                self.assertAlmostEqual(benchmark["valor"],serie.loc[year,"benchmark"],places=12)
                self.assertIn(str(int(serie.loc[year,"con_dato"])),benchmark["extra"])
                referencia=next(t for t in tips if t["serie"]=="reference" and t["year"]==year)
                self.assertNotIn("no disponible",referencia["extra"])
            self.assertNotIn('serie-comparison_band',html)
        self.assertIn("[data-tooltip-hit]",Path("selector.js").read_text())
        self.assertIn('nodo.remove()',Path("selector.js").read_text())


    def test_indicadores_ampliados(self):
        pruebas = [
            ("NMONPAGOLIC", "NMONPAGOLIC", None, 1, max, "Regresión lineal"),
            ("USUARIOS_POR_PUESTO", "NUSUARIOPROP", "NPUESTOSLECT", 1, min, "Media móvil de 3 años"),
            ("PCT_GASTO_ELECTRONICO", "GASTOINFOELECT", "GASTORECINFO", 100, max,
             "Suavizado exponencial simple"),
        ]
        for codigo, numerador, denominador, factor, mejor, modelo in pruebas:
            with self.subTest(codigo=codigo):
                carpeta = self.distribucion.parent / codigo
                serie = pd.read_csv(carpeta / "serie.csv", index_col="Anio", sep=";", decimal=",")
                self.assertTrue(serie.loc[2026:, "prevision"].notna().all())
                self.assertTrue(serie.loc[2026:, ["benchmark", "referencia"]].isna().all().all())

                def dato(year, centro):
                    valor = self.original.get((year, centro, numerador))
                    if denominador:
                        divisor = self.original.get((year, centro, denominador), 0)
                        return factor * (valor / divisor) if valor is not None and divisor > 0 else None
                    return valor

                for year, fila in serie.loc[:2025].iterrows():
                    casos = [dato(year, centro) for centro in self.presenciales - {"67"}
                             if self.original.get((year, centro, "NUSUARIOPROP"), 0) > 40000]
                    casos = [v for v in casos if v is not None and (factor != 100 or 0 <= v <= 100)]
                    self.assertAlmostEqual(fila.bus, dato(year, "67"))
                    self.assertAlmostEqual(fila.referencia, mejor([fila.bus, *casos]))
                    self.assertEqual(fila.bus_lider, factor != 100 and fila.bus == fila.referencia)
                    self.assertAlmostEqual(fila.benchmark, statistics.median(casos))
                    self.assertEqual(fila.con_dato, len(casos))
                if mejor is min:
                    self.assertTrue(serie.meta.lt(serie.limite).all())
                    self.assertTrue(serie.loc[:2025, "referencia"].le(serie.loc[:2025, "benchmark"]).all())
                if factor == 100:
                    for col in ["bus", "benchmark", "referencia", "prevision", "limite", "meta"]:
                        self.assertTrue(serie[col].dropna().between(0, 100).all())
