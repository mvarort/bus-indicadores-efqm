"""Composición estática y exportable de un indicador anual."""
from io import StringIO

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.path import Path
from matplotlib.ticker import FuncFormatter, MaxNLocator
from matplotlib.transforms import blended_transform_factory
import pandas as pd
import numpy as np

LIMITE = "#512060"
BUS = "#C8102E"
META = "#388E3C"
AZUL = "#D6E7F5"
BENCHMARK = "#4682B4"
REFERENCIA = "#163D70"
ALFA_BANDA = .53
TRAZO_BENCHMARK = (0, (4, 2.5))
GRIS_INTERVALO = "#3D4751"
SIMBOLO_INTERVALO = Path([(-.32, -.5), (.32, -.5), (0, -.5), (0, .5), (-.32, .5), (.32, .5)],
                         [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO])
ROSADO = "#F8D6DC"
TINTA = "#172637"
SECUNDARIO = "#45566A"
EXPORT_DPI = 200
TENDENCIA = "#374151"
PNG_OBJETIVO = 4_450_000


CONTROLES = {
    "Histórico": {"bus_actual": "Resultado BUS", "target_historical": "Meta histórica",
                  "threshold_historical": "Límite histórico"},
    "Comparaciones externas": {"benchmark": "Benchmark", "reference": "Referencia del grupo"},
    "Prospectiva": {"bus_forecast": "Previsión BUS", "target_future": "Meta futura",
                    "threshold_future": "Límite futuro"},
    "Tendencias": {"trend_historical": "Recta histórica descriptiva", "trend_future": "Recta de previsiones"},
}

# Orden físico, anchura y color compartidos por el dibujo y la interfaz.
BARRAS = (
    (("bus_actual", "bus", .36, BUS),
     ("target_historical", "meta", .18, META),
     ("threshold_historical", "limite", .18, LIMITE)),
    (("bus_forecast", "prevision", .36, BUS),
     ("target_future", "meta", .18, META),
     ("threshold_future", "limite", .18, LIMITE)),
)
CENTROS = (-.21, .09, .30)
SEPARACION = .03
ETIQUETAS_INICIALES = {"bus_actual", "bus_forecast"}


def recta_descriptiva(serie):
    """Resumen lineal de los valores recibidos, independiente del pronóstico."""
    validos = serie.dropna()
    if len(validos) < 2:
        return pd.Series(np.nan, index=serie.index)
    centro = float(validos.index.to_numpy().mean())
    x = validos.index.to_numpy(dtype=float) - centro
    pendiente, intercepto = np.linalg.lstsq(
        np.column_stack([x, np.ones(len(x))]), validos.to_numpy(dtype=float), rcond=None,
    )[0]
    return pd.Series(intercepto + pendiente*(serie.index.to_numpy()-centro), index=serie.index)


def numero(value, decimales=None, sufijo=""):
    entero, _, fraccion = f"{value:,.{2 if decimales is None else decimales}f}".partition(".")
    if decimales is None:
        fraccion = fraccion.rstrip("0")
    return entero.replace(",", ".") + (f",{fraccion}" if fraccion else "") + sufijo


def rotular_barras(ax, valores, serie, futuro, desplazamiento, color, formato):
    """Muestra las cifras de la BUS por defecto y prepara las de meta y límite."""
    bus = serie in ETIQUETAS_INICIALES
    tinta = color if futuro else "white"
    for year, value in valores.dropna().items():
        etiqueta = ax.annotate(
            formato(value), (year + desplazamiento, value), xytext=(0, -7),
            textcoords="offset points", ha="center", va="top", rotation=90,
            fontsize=9.5 if bus else 7.5, fontweight="bold", color=tinta, zorder=7,
            visible=bus,
        )
        etiqueta.set_gid(f"etiqueta-{serie}-{year}")


def rotular_comparacion(fig, ax, hist, fut, formato, formato_intervalo, nota_intervalo):
    """Alinea dos filas de cifras históricas y predictivas bajo cada año."""
    posicion = blended_transform_factory(ax.transData, fig.transFigure)

    def fila(serie, titulo, color, valores, limites, alineacion, y, visible, formatear=formato):
        textos = [(limites, titulo, alineacion), *[
            (year, formatear(valor), "center") for year, valor in valores.dropna().items()
        ]]
        for i, (x, valor, alineacion) in enumerate(textos):
            artista = fig.text(x, y, valor, transform=posicion, color=color,
                               fontsize=7, ha=alineacion, va="center", visible=visible)
            artista.set_gid(f"etiqueta-{serie}-fila-{i}")

    x_hist = hist.index[0] - .59
    fila("benchmark", "Benchmark", BENCHMARK, hist.benchmark, x_hist, "right", .185, False)
    fila("reference", "Referencia", REFERENCIA, hist.referencia, x_hist, "right", .171, False)
    if nota_intervalo:
        x_fut = hist.index[-1] + .5
        fila("prediction_interval-inf", "IP inf.", GRIS_INTERVALO, fut.prediccion_inferior_95,
             x_fut, "center", .185, True, formato_intervalo)
        fila("prediction_interval-sup", "IP sup.", GRIS_INTERVALO, fut.prediccion_superior_95,
             x_fut, "center", .171, True, formato_intervalo)


def grafico(panel, fin, titulo, subtitulo, unidad, modelo, ilustrativos,
            decimales=0, maximo=None, notas_indicador=(), polaridad="creciente", unidad_porcentual=False, nota_intervalo=None, periodo_ajuste=None, periodo_visible=None):
    sufijo = " %" if unidad_porcentual else ""
    def formato(valor):
        return numero(valor, decimales, sufijo)

    def formato_comparacion(valor):
        return numero(valor, decimales or None, sufijo)
    """Dibuja zonas comparativas, barras y notas utilizando los valores del CSV."""
    fig = Figure(figsize=(16, 7.4), facecolor="white")
    fig.set_label(titulo)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([.072, .228, .908, .511])
    hist = panel.loc[:fin]
    fut = panel.loc[fin + 1:]
    historica = hist.recta_ajustada if "recta_ajustada" in panel else recta_descriptiva(hist.bus)
    # Mismo ajuste matemático, dos tramos visuales sin segmento de unión.
    proyectada = fut.prevision if "recta_ajustada" in panel else recta_descriptiva(fut.prevision)
    referencias = {}
    for serie, columna, nombre, color, marcador, tamano in [
        ("benchmark", "benchmark", "Benchmark", BENCHMARK, "s", 6),
        ("reference", "referencia", "Referencia del grupo", REFERENCIA, "^", 7),
    ]:
        linea, = ax.plot(
            hist.index, hist[columna], label=nombre, color=color, linestyle="none",
            linewidth=1.1, marker=marcador, markersize=tamano, markerfacecolor=color,
            markeredgecolor="white", markeredgewidth=.8, zorder=6.8,
        )
        linea.set_gid(f"serie-{serie}-historico")
        referencias[serie] = linea

    lideres = hist.loc[hist.bus_lider.eq(True).fillna(False)]
    if not lideres.empty:
        destacados, = ax.plot(
            lideres.index, lideres.referencia, linestyle="none", marker="^", markersize=7,
            markerfacecolor=BUS, markeredgecolor=REFERENCIA, markeredgewidth=.85, zorder=6.9,
        )
        destacados.set_gid("serie-reference-liderazgo")

    for periodo, futuro, grupo in [(hist, False, BARRAS[0]), (fut, True, BARRAS[1])]:
        for (serie, columna, ancho, color), desplazamiento in zip(grupo, CENTROS):
            estilo = {"color": color}
            previsiones = serie == "bus_forecast"
            if futuro:
                estilo = {"facecolor": ROSADO if previsiones else "none",
                          "edgecolor": color, "linewidth": 1.1}
                if previsiones:
                    estilo["hatch"] = "///"
            valores = periodo[columna].dropna()
            barras = ax.bar(valores.index + desplazamiento, valores, width=ancho, zorder=3, **estilo)
            for year, barra in zip(valores.index, barras):
                barra.set_gid(f"serie-{serie}-barra-{year}")
            rotular_barras(ax, valores, serie, futuro, desplazamiento, color, formato)

    rotular_comparacion(fig, ax, hist, fut, formato_comparacion, formato, nota_intervalo)

    columnas_escala = ["bus", "benchmark", "referencia", "prevision", "limite", "meta"]
    if nota_intervalo:
        intervalos = fut[["prediccion_inferior_95", "prediccion_superior_95"]].dropna()
        for year, lo, hi in intervalos.itertuples():
            linea, = ax.plot(
                [year+CENTROS[0]-.075, year+CENTROS[0]+.075, float("nan"), year+CENTROS[0], year+CENTROS[0], float("nan"), year+CENTROS[0]-.075, year+CENTROS[0]+.075],
                [lo, lo, float("nan"), lo, hi, float("nan"), hi, hi],
                color=GRIS_INTERVALO, linewidth=.8, zorder=6,
            )
            linea.set_gid(f"serie-prediction_interval-{year}")
        columnas_escala.append("prediccion_superior_95")
    if nota_intervalo is not None:
        puntos, = ax.plot(fut.index + CENTROS[0], fut.prevision, linestyle="none", marker="o",
                          markersize=4, markerfacecolor="white", markeredgecolor=GRIS_INTERVALO,
                          markeredgewidth=.85, zorder=6.5)
        puntos.set_gid("serie-bus_forecast-punto")

    tendencias = []
    for serie, valores, trazo, nombre in [
        ("trend_historical", historica, "--", "Recta histórica descriptiva"),
        ("trend_future", proyectada, (0, (1.2, 2.1)), "Recta de previsiones"),
    ]:
        linea, = ax.plot(valores.index, valores, color=TENDENCIA, linewidth=2.2,
                         linestyle=trazo, marker="None", zorder=6.6, label=nombre)
        linea.set_gid(f"serie-{serie}-linea")
        if serie != "trend_future" or not fut.empty:
            tendencias.append((serie, linea))

    superior = panel[columnas_escala].max().max()
    ax.set_ylim(0, maximo if maximo is not None else max(superior * 1.13, 1e-9))
    # Mantiene barras proporcionadas incluso cuando solo se representa un año.
    margen = max(.52, (4 - len(panel))/2 + .52)
    ax.set_xlim(panel.index[0] - margen, panel.index[-1] + margen)
    ax.set_xticks(panel.index, [str(y) for y in panel.index], fontsize=9, fontweight="medium")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: numero(value, decimales if decimales and not unidad_porcentual else None, sufijo)))
    ax.tick_params(axis="both", length=0, pad=8, colors=SECUNDARIO, labelsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DFE5EC", linewidth=.65)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#AEBAC8")
    bloques = [(hist.index.to_numpy().mean(), "Histórico")]
    if not fut.empty:
        ax.axvline(fin + .5, color="#AEBAC8", linewidth=.8, linestyle=(0, (2, 4)), zorder=2)
        bloques.append((fut.index.to_numpy().mean(), "Prospectiva"))
    ax.text(ax.get_xlim()[0], 1.07, unidad, transform=ax.get_xaxis_transform(),
            size=9, color=SECUNDARIO, ha="left", va="bottom")
    for centro, nombre in bloques:
        ax.text(centro, 1.025, nombre, transform=ax.get_xaxis_transform(),
                size=10, weight="semibold", color=SECUNDARIO, ha="center")

    fig.text(.047, .941, titulo, fontsize=23, weight="bold", color=TINTA, va="top")
    fig.text(.048, .878, subtitulo, fontsize=11, color=SECUNDARIO, va="top")

    elementos = [
        ("bus_actual", Patch(facecolor=BUS, label="BUS")),
        ("target", Patch(facecolor=META, label="Meta")),
        ("threshold", Patch(facecolor=LIMITE, label="Límite")),
        ("bus_forecast", Patch(facecolor=ROSADO, edgecolor=BUS, hatch="///", label="Previsión BUS")),
        ("benchmark", referencias["benchmark"]),
        ("reference", referencias["reference"]),
    ]
    if fut.empty:
        elementos = [(id, muestra) for id, muestra in elementos if id != "bus_forecast"]
    if nota_intervalo:
        elementos.append(("prediction_interval", Line2D(
            [], [], color=GRIS_INTERVALO, linestyle="none", marker=SIMBOLO_INTERVALO,
            markersize=10, markeredgewidth=.8, label="Intervalo de predicción (95 %)",
        )))
    elementos.extend(tendencias)
    mitad = (len(elementos)+1)//2
    elementos = [e for i in range(mitad) for e in elementos[i::mitad]]
    leyenda = fig.legend(handles=[handle for _, handle in elementos],
                         loc="upper left", bbox_to_anchor=(.047, .842),
                         borderaxespad=0, ncols=mitad, frameon=False, fontsize=9.5,
                         columnspacing=1.65, handlelength=1.6, labelcolor=TINTA)
    for (serie, _), muestra, etiqueta in zip(elementos, leyenda.legend_handles, leyenda.get_texts()):
        muestra.set_gid(f"leyenda-{serie}-muestra")
        etiqueta.set_gid(f"leyenda-{serie}-texto")

    fig.add_artist(Line2D([.047, .98], [.155, .155], transform=fig.transFigure,
                          color="#DFE5EC", linewidth=.7))
    descripcion_referencia = "máximo descriptivo anual" if polaridad == "pendiente" else "mejor resultado anual"
    periodo = f" · ajuste {periodo_ajuste}" if periodo_ajuste else ""
    notas = [
        ("fuente", "Fuente  REBIUN Data Explorer."),
        ("comparacion", f"Cuadrado: Benchmark, mediana del grupo comparador excluida la BUS. Triángulo: Referencia del grupo, {descripcion_referencia}, incluida la BUS."),
        ("plan", "Metas y límites ilustrativos." if ilustrativos else "Metas y límites oficiales."),
        ("prevision", f"Previsión mediante {modelo.lower()}{periodo}. Estimaciones sujetas a incertidumbre."),
        ("tendencia", "Un único ajuste lineal, dos tramos separados: discontinuo en histórico y puntos en futuro. Sin segmento de unión entre ambos."),
    ]
    if periodo_visible:
        notas[0] = ("fuente", f"Fuente  REBIUN Data Explorer. Histórico mostrado: {periodo_visible}.")
    if fut.empty and periodo_ajuste:
        notas[3] = ("solo-historico", f"Ajuste predictivo: {periodo_ajuste}. Prospectiva oculta por el recorte del histórico.")
    if len(hist.bus.dropna()) < 2:
        notas[4] = ("tendencia", "Con un solo año no se estiman pendiente ni previsión. Seleccione al menos dos observaciones.")
    if nota_intervalo:
        notas.append(("intervalo", "Intervalo de predicción del 95 % nominal (remates grises). Cobertura sin calibrar con esta muestra."))
    elif nota_intervalo is not None:
        notas.append(("sin-intervalo", "Sin intervalo: se requieren al menos cinco años y dispersión residual positiva. Con 2–4 años, extrapolación orientativa."))
    if "prevision_sin_limitar" in fut:
        fuera = fut.index[fut.prevision_sin_limitar.notna() & fut.prevision.isna()].tolist()
        if fuera:
            notas.append(("dominio", "Sin previsión válida fuera del dominio natural en: " + ", ".join(map(str, fuera)) + ". No se fuerza la recta a los límites."))
    if not lideres.empty:
        notas.append(("liderazgo", "Triángulo rojo: la BUS alcanza el mejor resultado anual, incluidos los empates."))
    notas.extend((f"indicador-{i}", nota) for i, nota in enumerate(notas_indicador))
    separacion_notas = min(.023, .112 / max(1, len(notas) - 1))
    for i, (clave, nota) in enumerate(notas):
        artista = fig.text(.048, .132 - i * separacion_notas, nota, fontsize=9, color=SECUNDARIO, va="top")
        artista.set_gid(f"nota-{clave}")
    return fig


def exportar(fig, destino, sufijo=""):
    """Exporta la misma composición al PNG principal y al SVG vectorial."""
    from io import BytesIO
    dpi = EXPORT_DPI
    while True:
        salida = BytesIO()
        fig.savefig(salida, format="png", dpi=dpi, pil_kwargs={"optimize": True, "compress_level": 9})
        if salida.tell() <= PNG_OBJETIVO:
            (destino / f"grafica{sufijo}.png").write_bytes(salida.getvalue())
            break
        dpi *= .9
        if dpi < 40:
            raise ValueError("No se pudo exportar un PNG legible bajo el límite")
    (destino / f"grafica{sufijo}.svg").write_text(svg_figura(fig), encoding="utf-8")


def svg_figura(fig):
    opcionales = [artista for artista in [*fig.texts, *fig.axes[0].texts]
                  if (artista.get_gid() or "").startswith("etiqueta-") and not artista.get_visible()]
    for artista in opcionales:
        artista.set_visible(True)
    salida = StringIO()
    fig.savefig(salida, format="svg", metadata={"Title": fig.get_label(), "Date": None})
    svg = salida.getvalue()
    for artista in opcionales:
        grupo = f'<g id="{artista.get_gid()}"'
        svg = svg.replace(grupo + ">", grupo + ' style="display:none">', 1)
        artista.set_visible(False)
    return svg
