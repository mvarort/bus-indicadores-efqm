# Indicadores EFQM 2028

Prototipo de una lámina por indicador, preparada para incorporarse como imagen en la plataforma de evaluación EFQM. La página pública permite probar combinaciones de diez elementos principales en cuatro bloques, además del intervalo disponible. Los elementos visibles se reagrupan por año y determinan la leyenda, las notas y el PNG descargado. Cada serie tiene una casilla de cifras independiente. Las etiquetas aparecen cuando su serie es visible. Bajo el eje, los años históricos admiten cifras de Benchmark y Referencia. En los años futuros, «IP inf.» e «IP sup.» muestran los dos extremos del intervalo cuando está disponible y visible. «Restablecer selección» vuelve a mostrar todos los elementos y solo las cifras BUS. Los enlaces directos a PNG y SVG ofrecen la lámina con la selección inicial completa.

[Ver la lámina](https://mvarort.github.io/bus-indicadores-efqm/NPRESTDOMIC/) ·
[Descargar PNG de 3.200 × 1.480 px](https://mvarort.github.io/bus-indicadores-efqm/NPRESTDOMIC/grafica.png) ·
[SVG vectorial](https://mvarort.github.io/bus-indicadores-efqm/NPRESTDOMIC/grafica.svg) ·
[Serie CSV](https://mvarort.github.io/bus-indicadores-efqm/NPRESTDOMIC/serie.csv) ·
[Metodología y limitaciones](metodologia.md).


## Metodología

Consulta la [metodología de representación](metodologia.md), el
[estándar gráfico](metodologia.md#9-estándar-de-representación-gráfica),
el [registro de decisiones](metodologia.md#13-registro-de-decisiones)
y el [anexo predictivo](metodologia.md#anexo-técnico-y-resultados-reproducibles).

## Indicadores

- [Préstamos domiciliarios de material bibliográfico](https://mvarort.github.io/bus-indicadores-efqm/NPRESTDOMIC/).
- [Monografías electrónicas de pago](https://mvarort.github.io/bus-indicadores-efqm/NMONPAGOLIC/).
- [Personas usuarias por puesto de lectura](https://mvarort.github.io/bus-indicadores-efqm/USUARIOS_POR_PUESTO/).
- [Porcentaje del gasto en información electrónica](https://mvarort.github.io/bus-indicadores-efqm/PCT_GASTO_ELECTRONICO/).

Usa «Año inicial» y «Año final» para elegir el histórico utilizado por la regresión común. La misma recta continúa en los tres o cinco años siguientes al último año seleccionado. Cambiar los extremos recalcula previsiones e intervalos. Se mantienen los controles de series y cifras, los tooltips y la exportación del PNG visible.

Con un año no se estima previsión; con dos a cuatro, la extrapolación es orientativa y no tiene intervalo. Desde cinco observaciones y con dispersión residual positiva se ofrece el intervalo de nueva observación del 95 % nominal. Las previsiones fuera del dominio natural se omiten con aviso. El cálculo bruto y los coeficientes permanecen auditables. No se garantiza una mayor precisión por la continuidad visual.

Cada carpeta contiene `serie.csv`, `serie-5.csv`, los datos por ventana `serie-INICIO-FIN[-5].csv`, los metadatos `ajuste-INICIO-FIN[-5].json` y las tablas de validación temporal. Las vistas completas conservan PNG y SVG iniciales. [Método vigente MR-25](REGRESION_COMUN.md) y [motor anterior archivado](historial/2026-12-01-prevision-independiente/README.md).

## Instalación y generación

Con Python 3.11 y Node.js 22:

```sh
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python generar.py
python -m unittest -v
node --test test_colocacion.js test_png.js
python -m http.server 8000 --directory site
```

Abre http://localhost:8000. El generador obtiene los CSV públicos de la revisión fijada en `indicadores.json`. Para trabajar sin red, ejecuta `python generar.py --datos /ruta/a/data` y `REBIUN_DATOS=/ruta/a/data python -m unittest -v`. Usa la misma carpeta con ambos CSV originales.

## Actualización

- `datos.py` lee y cruza las fuentes.
- `regresion_comun.py` ajusta y valida el motor común; `prevision.py`, `intervalos.py` y `revision_predictiva.py` se conservan como antecedentes técnicos.
- `colocacion.js` mide el espacio disponible a partir de cajas y segmentos. La vista web y la generación local comparten ese algoritmo. La BUS se coloca primero y las etiquetas se vuelven a situar al cambiar la vista o exportar.
- `grafico.py` compone una figura estática con Matplotlib y exporta PNG y SVG.
- `generar.py` escribe la página de cada indicador, ambas imágenes y sus CSV.
- `png.js` comprime sin pérdida y comprueba el máximo de 4.450.000 bytes antes de reducir dimensiones.
- `selector.js` actualiza la figura SVG incrustada y rasteriza esa misma versión a PNG de 3.200 × 1.480 px.
- `indicadores.json` contiene periodo, revisión de origen, regla del grupo y metas y límites por indicador y año. Los valores incluidos para 2016–2030 son ilustrativos. Cuando existan valores oficiales, sustituye las dos series completas y actualiza `ilustrativos`.

El generador reutiliza esta composición para indicadores anuales de escala no negativa. Añade una clave de indicador con variable REBIUN o fórmula de razón, título, subtítulo, unidad, precisión, polaridad, límites naturales, configuración predictiva, notas y metas y límites por año. Usa `mejor: max` para polaridad creciente y `mejor: min` para decreciente. Si la polaridad está pendiente, documenta explícitamente una referencia descriptiva. Revisa la idoneidad estadística y comparativa para cada incorporación. Los contrastes automatizados cubren las cuatro series de la revisión publicada.

Los originales se consultan desde una revisión fija. Al cambiarla, contrasta las definiciones y las campañas, regenera, valida la serie y actualiza la documentación y `datos_procesados/`. Los CSV usan punto y coma, coma decimal y UTF-8 con BOM. La [instantánea procesada](datos_procesados/) conserva la serie anual, los miembros del grupo, la validación por horizonte y los errores por origen.

## Publicación

En Settings → Pages, se selecciona GitHub Actions como origen. Un cambio en `main` o la ejecución manual del workflow genera `site/`, ejecuta las pruebas y despliega. La imagen puede utilizarse de forma independiente de la página.

## Antecedente: revisión inicial del asesor · 30/11/2026

Tendencia histórica descriptiva (media móvil retrospectiva de tres años calculada antes del recorte) y tendencia futura discontinua con las previsiones vigentes. Ambas tienen controles independientes. Las barras se ordenan BUS, Meta y Límite; las comparaciones se mantienen provisionalmente como líneas. El PNG conserva la selección y se comprime sin pérdida para quedar por debajo de 4.450.000 bytes, con reducción de dimensiones solo si resulta necesaria. Modelos, intervalos y datos comparativos no cambian. Véanse MR-17 a MR-20 en la metodología.

## Antecedente superado por MR-25: modelo tras consolidar la prueba de préstamos · 30/11/2026

Los cuatro indicadores usan cuadrados para Benchmark y triángulos para Referencia, sin líneas comparativas ni banda. La recta histórica se ajusta a la ventana visible; la recta futura resume por separado las previsiones existentes. Las barras y sus cifras conservan los valores anuales originales. El ajuste predictivo y los intervalos permanecen independientes del recorte.

Hover, pulsación y foco de teclado muestran año, dato y unidad. Benchmark incluye bibliotecas con dato y elegibles; Referencia identifica las instituciones que alcanzan el extremo, incluidos empates y BUS. Los paneles interactivos y sus áreas de captura quedan fuera del PNG. Las etiquetas numéricas siguen siendo seleccionables. Véanse MR-21–MR-23 y los módulos `tooltips.py` y `tooltips.js`.


**Aclaración del usuario, 01/12/2026:** mantener la ruptura visual entre histórico y previsión. Se dibujan como dos segmentos independientes, sin unir el último año histórico con el primero futuro; se conserva el mismo ajuste matemático y controles separados.
