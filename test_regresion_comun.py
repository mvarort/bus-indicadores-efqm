import unittest
import numpy as np
import pandas as pd
import statsmodels.api as sm
from regresion_comun import ajustar, panel_ventana


class RegresionComun(unittest.TestCase):
    def test_instantanea_historica_integra(self):
        from pathlib import Path
        import json,hashlib
        raiz=Path('historial/2026-12-01-prevision-independiente')
        manifest=json.loads((raiz/'manifest.json').read_text(encoding='utf-8'))
        for archivo in manifest['archivos']:
            self.assertEqual(hashlib.sha256((raiz/archivo['copia']).read_bytes()).hexdigest(),archivo['sha256'])

    def test_intervalo_independiente_statsmodels(self):
        y=pd.Series([10,14,13,19,17,21,24,23],index=range(2016,2024))
        p,m=ajustar(y,5,(None,None))
        modelo=sm.OLS(y.to_numpy(),sm.add_constant(np.arange(8))).fit()
        independiente=modelo.get_prediction(sm.add_constant(np.arange(8,13))).summary_frame()
        np.testing.assert_allclose(p.loc[2024:,'prevision'],independiente['mean'])
        np.testing.assert_allclose(p.loc[2024:,'prediccion_inferior_95'],independiente.obs_ci_lower)
        np.testing.assert_allclose(p.loc[2024:,'prediccion_superior_95'],independiente.obs_ci_upper)
        self.assertTrue(m['intervalo'])

    def test_insuficientes_y_recta_perfecta(self):
        for valores in ([5],[5,7],[5,7,6,9],[5,7,9,11,13]):
            p,m=ajustar(pd.Series(valores,index=range(2020,2020+len(valores))),5)
            self.assertFalse(m['intervalo'])
            self.assertTrue(p.prediccion_inferior_95.isna().all())
            if len(valores)==1:self.assertTrue(p.prevision.isna().all())

    def test_dominio_no_aplana_recta(self):
        p,m=ajustar(pd.Series([90,92,94,96,98],index=range(2020,2025)),5,(0,100))
        self.assertEqual(p.loc[2025,'prevision'],100)
        self.assertTrue(p.loc[2026:,'prevision'].isna().all())
        self.assertGreater(p.loc[2026,'prevision_sin_limitar'],100)
        self.assertEqual(m['fuera_dominio'],[2026,2027,2028,2029])

    def test_recorte_no_utiliza_anios_posteriores(self):
        hist=pd.DataFrame({'bus':[10,12,11,15,14,99999]},index=range(2016,2022))
        ajuste={'limites_naturales':[0,None],'metas':{str(a):30 for a in range(2016,2027)},
                'limites':{str(a):5 for a in range(2016,2027)},'ilustrativos':True}
        p,m=panel_ventana(hist,2016,2020,5,ajuste)
        hist.loc[2021,'bus']=-99999
        otro,_=panel_ventana(hist,2016,2020,5,ajuste)
        np.testing.assert_allclose(p.prevision,otro.prevision,equal_nan=True)
        self.assertTrue(p.loc[2021:,'bus'].isna().all())
        corto,_=panel_ventana(hist,2018,2020,3,ajuste)
        self.assertNotAlmostEqual(p.loc[2021,'prevision'],corto.loc[2021,'prevision'])
        tres,_=panel_ventana(hist,2016,2020,3,ajuste)
        np.testing.assert_allclose(p.loc[2021:2023,'prevision'],tres.loc[2021:2023,'prevision'])
