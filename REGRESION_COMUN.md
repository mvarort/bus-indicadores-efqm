# MR-25 · Regresión del periodo seleccionado · 01/12/2026

## Acuerdo y alcance vigente

El usuario solicita una relación directa entre el histórico elegido y el futuro, con la misma regla en todos los indicadores, y autoriza aplicarla. Este acuerdo sustituye las recetas predictivas individuales y la independencia entre recorte y ajuste de MR-16, MR-21 y MR-24. No constituye una reproducción del motor interno de Power BI ni acredita una mejora de precisión predictiva.

Se estima una regresión lineal por mínimos cuadrados ordinarios sobre **todos y solo los años históricos seleccionados**, sin ponderaciones ni selección manual por indicador. Se usan años centrados para estabilidad numérica. El histórico muestra los valores ajustados y el futuro prolonga exactamente la misma ecuación. Por indicación expresa del usuario, los trazos permanecen separados: el histórico termina en el último año observado y el futuro empieza en el primer año previsto. No hay segmento de unión. Comparten ecuación, sin mezclar ambos tramos. Se conserva el trazo discontinuo histórico y el punteado futuro. Las barras previstas corresponden a esa recta, sin redondear el cálculo; el formato numérico se aplica al mostrarlo.

Cambiar cualquiera de los extremos del histórico recalcula pendiente, intercepto, previsiones e intervalos. Los horizontes son tres o cinco años posteriores al último año seleccionado; los tres primeros coinciden. Al terminar el recorte antes de 2025, no se incorporan observaciones posteriores, aunque la fuente las contenga. No se representa como observado un dato oculto en la ventana.

## Incertidumbre y dominio

- Un año: no se estima pendiente ni previsión. Dos a cuatro años: extrapolación orientativa, sin intervalo.
- Desde cinco observaciones y con dispersión residual positiva: intervalo de **nueva observación** anual del 95 % nominal, con t de Student y `n−2` grados de libertad. El mínimo de cinco es una regla operativa común, no un mínimo matemático universal.
- Margen: `t(0,975; n−2) × s × √(1 + 1/n + (año−media_años)²/Sxx)`. Incluye incertidumbre residual y de los coeficientes. Una recta perfecta no produce una apariencia artificial de certeza mediante intervalos de anchura cero.
- Las restricciones naturales configuradas siguen vigentes: mínimo cero y máximo 100 para porcentajes. Una predicción central fuera del dominio se omite de la gráfica, se señala en la nota y se conserva sin limitar en el CSV. No se aplana la recta contra cero o cien. Los extremos de intervalos de puntos válidos se intersectan con el dominio; se conservan los coeficientes y la fórmula para auditar el cálculo.

Los intervalos suponen una relación lineal estable, errores independientes y condiciones del modelo de regresión; el nivel es nominal, sin calibración garantizada. Las rupturas y las ventanas cortas pueden producir extrapolaciones poco útiles. La continuidad gráfica por sí sola no demuestra capacidad predictiva. No se alteran datos observados, comparadores, metas ni límites.

## Trazabilidad y contraste

`regresion_comun.py` contiene ajuste y validación. Cada carpeta del indicador incluye `serie.csv`, `serie-5.csv`, y por recorte `serie-INICIO-FIN.csv`/`serie-INICIO-FIN-5.csv`, además de los metadatos `ajuste-INICIO-FIN[-5].json`. Se registran recta, previsión bruta, previsión admisible, dominio y extremos del intervalo. `ajuste-publicado.csv` identifica la vista inicial.

`errores-validacion.csv` contiene la validación temporal con orígenes crecientes desde cinco observaciones. `validacion.csv` resume MAE, RMSE, casos válidos, fuera de dominio e intervalos estimables y cubiertos por horizonte. La cobertura se interpreta como `cubiertos/estimables`, indicando siempre el denominador; no se confunde con todos los casos ni con una garantía del 95 %. Estas tablas describen el motor común; no son una clasificación para volver a escoger un modelo individual.

La revisión anterior, su configuración, sus tablas y sus scripts se conservan con SHA-256 en [historial](historial/2026-12-01-prevision-independiente/README.md), revisión `a0f463f7ed8116f5692d9912e0969d5b6af91351`. Las referencias anteriores a modelos vigentes y recortes sin recalcular quedan como antecedentes superados por MR-25.

Pruebas: contraste independiente con OLS de Statsmodels y sus intervalos para nueva observación; ausencia de filtración de años posteriores; cambio de ventana; coincidencia entre horizontes; muestras insuficientes; valores fuera de dominio; separación de trazos con una misma ecuación; conservación de planificación; generación de 440 vistas; tooltips táctiles y PNG.

Referencias técnicas: [regresión temporal, Forecasting: Principles and Practice](https://otexts.com/fpp3/regression.html), [Statsmodels get_prediction](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.RegressionResults.get_prediction.html).


**Aclaración del usuario, 01/12/2026:** mantener la ruptura visual entre histórico y previsión. Se dibujan como dos segmentos independientes, sin unir el último año histórico con el primero futuro; se conserva el mismo ajuste matemático y controles separados.
