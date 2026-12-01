"""Una regresión OLS del periodo elegido para histórico, futuro e intervalos."""
import numpy as np
import pandas as pd
from scipy.stats import t

MODELO='Regresión lineal del periodo seleccionado'


def ajustar(serie, horizonte, limites=(0,None), minimo_intervalo=5):
    """Devuelve datos sin redondear y metadatos de un único ajuste centrado."""
    if serie.empty or not serie.index.is_unique or not serie.index.is_monotonic_increasing:
        raise ValueError('Se requiere una serie anual ordenada, no vacía y sin duplicados')
    if not np.isfinite(serie.to_numpy(dtype=float)).all():
        raise ValueError('No se ajustan ni rellenan observaciones ausentes')
    if list(serie.index)!=list(range(int(serie.index[0]),int(serie.index[-1])+1)):
        raise ValueError('Se requieren campañas anuales consecutivas')
    if horizonte not in (0,1,2,3,4,5):raise ValueError('Horizonte no admitido')
    n=len(serie);inicial=int(serie.index[0]);final=int(serie.index[-1])
    indice=pd.Index(range(inicial,final+horizonte+1),name='Anio')
    resultado=pd.DataFrame(index=indice)
    for c in ['recta_ajustada','prevision_sin_limitar','prevision','prediccion_inferior_95','prediccion_superior_95']:
        resultado[c]=np.nan
    resultado['dominio_valido']=False
    meta=dict(modelo=MODELO,inicio=inicial,fin=final,n=n,horizonte=horizonte,
              pendiente=None,intercepto_centrado=None,centro_anio=None,
              intervalo=False,motivo_intervalo='Datos insuficientes',fuera_dominio=[])
    if n<2:return resultado,meta
    x=serie.index.to_numpy(dtype=float);y=serie.to_numpy(dtype=float)
    centro=float(x.mean());sxx=float(np.sum((x-centro)**2))
    pendiente=float(np.sum((x-centro)*(y-y.mean()))/sxx)
    valores=float(y.mean())+pendiente*(indice.to_numpy()-centro)
    resultado['recta_ajustada']=valores
    futuro=indice>final
    resultado.loc[futuro,'prevision_sin_limitar']=valores[futuro]
    validos=np.isfinite(valores)
    minimo,maximo=limites
    if minimo is not None:validos &= valores>=minimo
    if maximo is not None:validos &= valores<=maximo
    resultado['dominio_valido']=validos
    resultado.loc[futuro & validos,'prevision']=valores[futuro & validos]
    meta.update(pendiente=pendiente,intercepto_centrado=float(y.mean()),centro_anio=centro,
                fuera_dominio=[int(a) for a in indice[futuro & ~validos]])
    residuos=y-valores[~futuro]
    sse=float(np.sum(residuos**2))
    # Regla operativa homogénea: al menos cinco años y dispersión residual positiva.
    if n<minimo_intervalo:
        meta['motivo_intervalo']=f'Menos de {minimo_intervalo} observaciones'
    elif sse<=np.finfo(float).eps*max(float(np.sum(y*y)),1):
        meta['motivo_intervalo']='Sin dispersión residual estimable'
    else:
        varianza=sse/(n-2)
        nuevos=indice[futuro].to_numpy(dtype=float)
        margen=t.ppf(.975,n-2)*np.sqrt(varianza*(1+1/n+(nuevos-centro)**2/sxx))
        inferior=valores[futuro]-margen;superior=valores[futuro]+margen
        if minimo is not None:inferior=np.maximum(inferior,minimo)
        if maximo is not None:superior=np.minimum(superior,maximo)
        resultado.loc[futuro,'prediccion_inferior_95']=np.where(validos[futuro],inferior,np.nan)
        resultado.loc[futuro,'prediccion_superior_95']=np.where(validos[futuro],superior,np.nan)
        meta.update(intervalo=bool(np.isfinite(resultado.loc[futuro,'prediccion_inferior_95']).any()),
                    motivo_intervalo='t de Student, nueva observación anual; 95 % nominal',
                    varianza_residual=varianza,grados_libertad=n-2)
    return resultado,meta


def panel_ventana(historico,inicial,final,horizonte,ajuste,minimo_intervalo=5):
    observaciones=historico.loc[inicial:final].copy()
    calculo,meta=ajustar(observaciones.bus,horizonte,ajuste['limites_naturales'],minimo_intervalo)
    panel=observaciones.reindex(calculo.index)
    for c in calculo:panel[c]=calculo[c]
    for columna,clave in [('meta','metas'),('limite','limites')]:
        valores=pd.Series({int(a):v for a,v in ajuste[clave].items()},dtype=float)
        panel[columna]=valores.reindex(panel.index)
        if not np.isfinite(panel[columna]).all():raise ValueError(f'Falta planificación para {columna}')
        minimo,maximo=ajuste['limites_naturales']
        if ((minimo is not None and panel[columna].lt(minimo).any()) or
                (maximo is not None and panel[columna].gt(maximo).any())):
            raise ValueError(f'Planificación fuera del dominio natural: {columna}')
    if ajuste.get('polaridad')=='decreciente' and not panel.meta.lt(panel.limite).all():
        raise ValueError('La meta debe ser menor que el límite para polaridad decreciente')
    panel['naturaleza_bus']=['Observado' if a<=final else 'Previsto' for a in panel.index]
    panel['naturaleza_plan']='Ilustrativo' if ajuste['ilustrativos'] else 'Oficial'
    return panel,meta


def validar(serie,horizonte,limites,minimo_intervalo=5):
    filas=[]
    for corte in range(5,len(serie)):
        muestra=serie.iloc[:corte];h=min(horizonte,len(serie)-corte)
        pred,_=ajustar(muestra,h,limites,minimo_intervalo)
        for paso in range(1,h+1):
            anio=int(muestra.index[-1]+paso);r=pred.loc[anio]
            observado=float(serie.loc[anio]);lo=r.prediccion_inferior_95;hi=r.prediccion_superior_95
            filas.append(dict(modelo=MODELO,origen=int(muestra.index[-1]),horizonte=paso,anio=anio,
                              observado=observado,previsto=r.prevision,inferior=lo,superior=hi,
                              cubierto=bool(lo<=observado<=hi) if np.isfinite(lo) and np.isfinite(hi) else None,
                              fuera_dominio=not bool(r.dominio_valido)))
    detalle=pd.DataFrame(filas);metricas=[]
    for paso,g in detalle.groupby('horizonte'):
        delta=g.previsto-g.observado
        metricas.append(dict(horizonte=paso,n=len(g),validos=int(delta.notna().sum()),
            fuera_dominio=int(g.fuera_dominio.sum()),mae=delta.abs().mean(),rmse=np.sqrt((delta**2).mean()),
            estimables=int(g.cubierto.notna().sum()),cubiertos=int(g.cubierto.eq(True).sum())))
    return detalle,pd.DataFrame(metricas)
