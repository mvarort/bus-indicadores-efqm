"""Genera la aplicación estática y las tablas reproducibles de cada indicador."""
import argparse
import json
from hashlib import sha256
from itertools import combinations_with_replacement
from html import escape
from pathlib import Path
from string import Template

import numpy as np
import pandas as pd

from datos import cargar, preparar
from etiquetas import geometria_etiquetas, situar_estaticas
from grafico import BARRAS, CENTROS, CONTROLES, ETIQUETAS_INICIALES, SEPARACION, exportar, grafico, svg_figura
from regresion_comun import MODELO, panel_ventana, validar
from tooltips import datos_tooltips


def csv(df, salida, nombre, index=False):
    df.to_csv(salida / nombre, index=index, encoding="utf-8-sig", sep=";", decimal=",")


def pagina(config, codigo, datos, centros, root, version_selector):
    ajuste = config["indicadores"][codigo]
    fin = config["fin"]
    hist, miembros = preparar(datos, centros, config, codigo)
    destino = root / codigo
    destino.mkdir(parents=True, exist_ok=True)
    # Tablas derivadas del motor anterior: conservadas en historial, fuera del motor activo.
    for nombre in ('seleccion.csv','revision-candidatos.csv','revision-errores.csv',
                   'revision-metricas.csv','revision-escenarios.csv'):
        (destino / nombre).unlink(missing_ok=True)
    csv(miembros, destino, "grupo.csv")
    detalle, metricas = validar(hist.bus, max(config["horizontes"]), ajuste["limites_naturales"])
    csv(metricas, destino, "validacion.csv")
    csv(detalle, destino, "errores-validacion.csv")
    csv(detalle, destino, "validacion-intervalos.csv")
    csv(metricas, destino, "cobertura-intervalos.csv")
    for inicial, final in combinations_with_replacement(range(config["inicio"], fin + 1), 2):
        completa = (inicial, final) == (config["inicio"], fin)
        for horizonte in config["horizontes"]:
            vista, meta = panel_ventana(hist, inicial, final, horizonte, ajuste)
            sufijo = "" if horizonte == config["horizonte"] else f"-{horizonte}"
            nombre = f"serie{sufijo}.csv" if completa else f"serie-{inicial}-{final}{sufijo}.csv"
            csv(vista, destino, nombre, index=True)
            (destino / f"ajuste-{inicial}-{final}{sufijo}.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            if completa and not sufijo:
                csv(pd.DataFrame([meta]), destino, "ajuste-publicado.csv")
            periodo = f"{inicial}–{final} (n={meta['n']})"
            nota = meta['motivo_intervalo'] if meta['intervalo'] else ""
            dibujar_pagina(config, codigo, ajuste, vista, MODELO, destino, horizonte, sufijo,
                           nota, version_selector, periodo,
                           final_visible=None if completa else final)


def opciones_anuales(inicio, fin, seleccionado, menor, mayor):
    opciones = []
    for year in range(inicio, fin + 1):
        estado = " selected" if year == seleccionado else ""
        if not menor <= year <= mayor:
            estado += " disabled"
        opciones.append(f'<option value="{year}"{estado}>{year}</option>')
    return "".join(opciones)


def dibujar_pagina(config, codigo, ajuste, panel, modelo, destino, horizonte, sufijo,
                  nota_intervalo, version_selector, periodo_ajuste, final_visible=None):
    fin = config["fin"]
    inicial = int(panel.index[0])
    final = fin if final_visible is None else final_visible
    periodo_visible = f"{inicial}–{final}" if inicial != final else str(inicial)
    subtitulo = ajuste.get("subtitulo", config["subtitulo"])
    fig = grafico(panel, final, ajuste["titulo"], f"{subtitulo} · Histórico: {periodo_visible}",
                  ajuste["unidad"], modelo, ajuste["ilustrativos"], decimales=ajuste["decimales"],
                  maximo=ajuste["limites_naturales"][1], notas_indicador=ajuste["notas"],
                  polaridad=ajuste["polaridad"], unidad_porcentual=ajuste.get("formato") == "porcentaje",
                  nota_intervalo=nota_intervalo, periodo_ajuste=periodo_ajuste, periodo_visible=periodo_visible)
    disposicion = geometria_etiquetas(fig)
    if final_visible is None:
        situar_estaticas(fig, disposicion)
        exportar(fig, destino, sufijo)
        svg = (destino / f"grafica{sufijo}.svg").read_text(encoding="utf-8")
        archivo = f"{horizonte}.html" if sufijo else "index.html"
    else:
        svg = svg_figura(fig)
        variante = f"-{horizonte}" if horizonte and horizonte != config["horizonte"] else ""
        archivo = f"historico-{inicial}-{final}{variante}.html"
    plantilla = Path(__file__).with_name("pagina.html").read_text(encoding="utf-8")
    controles = []
    for titulo, opciones in CONTROLES.items():
        casillas = []
        for serie, nombre in opciones.items():
            marcada = " checked" if serie in ETIQUETAS_INICIALES else ""
            if serie == "comparison_band" or serie.startswith("trend_"):
                cifra = f'<input type="checkbox" data-etiqueta="{serie}" disabled hidden><span aria-hidden="true">—</span>'
            else:
                cifra = f'<input type="checkbox" data-etiqueta="{serie}" aria-label="Cifras de {nombre}"{marcada}>'
            casillas.append(
                f'<label{" hidden" if serie == "trend_future" and not horizonte else ""}><input type="checkbox" name="{serie}" checked> {nombre}</label>'
                + cifra
            )
        controles.append(
            f'<fieldset{" hidden" if titulo == "Prospectiva" and not horizonte else ""}><legend>{titulo}</legend><div class="series">'
            f'<span>Serie</span><span>Cifras</span>{"".join(casillas)}</div></fieldset>'
        )
    svg = svg[svg.index("<svg "):]
    escala = fig.axes[0].get_position().width * fig.get_figwidth() * 72 / np.ptp(fig.axes[0].get_xlim())
    geometria = {
        **disposicion, "escala": escala, "separacion": SEPARACION,
        "tooltips": datos_tooltips(fig, panel, final, ajuste,
            pd.read_csv(destino / "grupo.csv", sep=";",decimal=",") if (destino / "grupo.csv").exists() else None),
        "grupos": [[{"id": serie, "ancho": ancho, "origen": origen, "color": color}
                    for (serie, _, ancho, color), origen in zip(grupo, CENTROS)]
                   for grupo in BARRAS],
    }
    opciones = []
    for otro_id, otro in config["indicadores"].items():
        seleccionado = " selected" if otro_id == codigo else ""
        opciones.append(f'<option value="../{escape(otro_id)}/"{seleccionado}>{escape(otro["titulo"])}</option>')
    horizontes = []
    for opcion in config["horizontes"]:
        seleccionado = " selected" if opcion == horizonte else ""
        horizontes.append(f'<option value="{opcion}"{seleccionado}>{opcion} años · {final + 1}–{final + opcion}</option>')
    html = Template(plantilla).substitute(
        titulo=escape(ajuste["titulo"]), indicadores="".join(opciones), controles="".join(controles), grafica=svg,
        geometria=json.dumps(geometria), version_selector=version_selector,
        horizontes="".join(horizontes), horizonte=horizonte, codigo=escape(codigo),
        inicio_disponible=config["inicio"], fin_disponible=fin,
        horizonte_inicial=config["horizonte"], prospectiva_oculta="" if horizonte else " hidden",
        anios_iniciales=opciones_anuales(config["inicio"], fin, inicial, config["inicio"], final),
        anios_finales=opciones_anuales(config["inicio"], fin, final, inicial, fin),
        intervalo_control="" if nota_intervalo else " disabled",
    )
    (destino / archivo).write_text(html, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datos", type=Path, help="Carpeta local con los dos CSV originales")
    parser.add_argument("--salida", type=Path, default=Path("site"))
    args = parser.parse_args()
    config = json.loads(Path(__file__).with_name("indicadores.json").read_text(encoding="utf-8"))
    args.salida.mkdir(parents=True, exist_ok=True)
    datos, centros = cargar(config, args.datos)
    script = Path(__file__).with_name("selector.js").read_bytes()
    (args.salida / "selector.js").write_bytes(script)
    colocacion = Path(__file__).with_name("colocacion.js").read_bytes()
    (args.salida / "colocacion.js").write_bytes(colocacion)
    png = Path(__file__).with_name("png.js").read_bytes()
    (args.salida / "png.js").write_bytes(png)
    tooltips = Path(__file__).with_name("tooltips.js").read_bytes()
    (args.salida / "tooltips.js").write_bytes(tooltips)
    version_selector = sha256(script + colocacion + png + tooltips).hexdigest()[:12]
    # En Pages los archivos técnicos viven en GitHub; las tablas, en cada lámina.
    import re
    metodologia = Path(__file__).with_name("metodologia.md").read_text(encoding="utf-8")
    metodologia = metodologia.replace("](datos_procesados/", "](NPRESTDOMIC/")
    metodologia = re.sub(r'\]\(([^):#]+\.(?:py|js|json))(#[^)]*)?\)',
        lambda m: f'](https://github.com/mvarort/bus-indicadores-efqm/blob/main/{m[1]}{m[2] or ""})', metodologia)
    (args.salida / "metodologia.md").write_text(metodologia, encoding="utf-8")
    # La documentación vigente y sus antecedentes deben abrirse desde Pages.
    import shutil
    (args.salida / "REGRESION_COMUN.md").write_bytes(Path(__file__).with_name("REGRESION_COMUN.md").read_bytes())
    shutil.copytree(Path(__file__).with_name("historial"), args.salida / "historial", dirs_exist_ok=True)
    enlaces = []
    for codigo, ajuste in config["indicadores"].items():
        pagina(config, codigo, datos, centros, args.salida, version_selector)
        enlaces.append(f'<li><a href="{escape(codigo)}/">{escape(ajuste["titulo"])}</a></li>')
    redirect = ""
    if enlaces:
        redirect = f'<meta http-equiv="refresh" content="0;url={escape(next(iter(config["indicadores"])))}/">'
    (args.salida / "index.html").write_text(
        f'<!doctype html><html lang="es"><meta charset="utf-8">{redirect}<title>Indicadores BUS</title>'
        f'<h1>Indicadores BUS</h1><ul>{"".join(enlaces)}</ul></html>', encoding="utf-8"
    )


if __name__ == "__main__":
    main()
