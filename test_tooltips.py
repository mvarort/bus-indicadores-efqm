import json
from pathlib import Path
import unittest
import pandas as pd
from grafico import grafico
from tooltips import datos_tooltips


class Tooltips(unittest.TestCase):
    def test_empates_instituciones_y_tamano_del_grupo(self):
        config=json.loads(Path("indicadores.json").read_text(encoding="utf-8"))
        ajuste=config["indicadores"]["NMONPAGOLIC"]
        panel=pd.read_csv("site/NMONPAGOLIC/serie.csv",index_col="Anio",sep=";",decimal=",")
        grupo=pd.DataFrame({"Anio":[2025,2025,2025],"Biblioteca":["Ejemplo A","Ejemplo B","Ejemplo C"],"referencia":[True,True,False]})
        fig=grafico(panel,2025,"Prueba","","Monografías","Modelo",True)
        datos=datos_tooltips(fig,panel,2025,ajuste,grupo)
        referencia=next(d for d in datos if d["serie"]=="reference" and d["year"]==2025)
        for nombre in ["Ejemplo A","Ejemplo B","Universidad de Sevilla (BUS)"]:
            self.assertIn(nombre,referencia["extra"])
        self.assertNotIn("Ejemplo C",referencia["extra"])
        benchmark=next(d for d in datos if d["serie"]=="benchmark" and d["year"]==2025)
        self.assertIn(str(int(panel.loc[2025,"con_dato"])),benchmark["extra"])
        self.assertEqual(benchmark["valor"],panel.loc[2025,"benchmark"])
        self.assertEqual(len([d for d in datos if d["elemento"] and "-barra-" in d["elemento"]]),39)
