"use strict";

// Capa de interacción eliminada expresamente de la copia que se exporta.
const tooltip = document.createElement("div");
tooltip.id = "tooltip-grafica";
tooltip.setAttribute("role", "status");
tooltip.hidden = true;
document.body.append(tooltip);
const accesos = [];
function textoTooltip(dato) {
    const valor = new Intl.NumberFormat("es-ES", {maximumFractionDigits:20}).format(dato.valor);
    const superior = dato.superior === undefined ? "" : ` – ${new Intl.NumberFormat("es-ES",{maximumFractionDigits:20}).format(dato.superior)}`;
    return `${dato.nombre} · ${dato.year}\n${valor}${superior}${dato.porcentaje ? " %" : ""} ${dato.porcentaje ? "" : dato.unidad}\n${dato.extra}`.trim();
}
function mostrarTooltip(nodo, dato) {
    tooltip.textContent = textoTooltip(dato);
    tooltip.hidden = false;
    const caja = nodo.getBoundingClientRect();
    tooltip.style.left = `${Math.max(8, Math.min(caja.x+caja.width/2, innerWidth-tooltip.offsetWidth-8))}px`;
    tooltip.style.top = `${Math.max(8, Math.min(caja.y-tooltip.offsetHeight-8, innerHeight-tooltip.offsetHeight-8))}px`;
}
function instalarTooltips() {
    // Las zonas de símbolos deben quedar por encima de las rectas próximas.
    const prioridad = dato => dato.serie.startsWith("trend_") ? 0 :
        ["benchmark","reference"].includes(dato.serie) ? 2 : 1;
    for (const dato of [...(geometria.tooltips || [])].sort((a,b)=>prioridad(a)-prioridad(b))) {
        let nodo = dato.elemento ? grafica.querySelector(`[id="${dato.elemento}"]`) : null;
        if (!nodo) {
            nodo = document.createElementNS(grafica.namespaceURI,"circle");
            nodo.setAttribute("cx",dato.x); nodo.setAttribute("cy",dato.y);
            nodo.setAttribute("r",8); nodo.setAttribute("fill","transparent");
            nodo.setAttribute("data-tooltip-hit","");
            grafica.append(nodo);
        }
        nodo.setAttribute("tabindex","0");
        nodo.setAttribute("aria-label",textoTooltip(dato));
        nodo.setAttribute("role","img");
        nodo.style.cursor="help";
        nodo.addEventListener("pointerenter",()=>mostrarTooltip(nodo,dato));
        nodo.addEventListener("pointerleave",event=>{if(event.pointerType!=="touch") tooltip.hidden=true;});
        nodo.addEventListener("focus",()=>mostrarTooltip(nodo,dato));
        nodo.addEventListener("blur",()=>{tooltip.hidden=true;});
        nodo.addEventListener("click",event=>{event.stopPropagation();mostrarTooltip(nodo,dato);});
        accesos.push({nodo,dato});
    }
    for (const serie of ["trend_historical","trend_future"]) {
        const linea = grafica.querySelector(`[id="serie-${serie}-linea"]`);
        const puntos = (geometria.tooltips || []).filter(d=>d.serie===serie);
        if (!linea || !puntos.length) continue;
        const mostrarCercano = event => {
            const matriz = grafica.getScreenCTM();
            const x = (event.clientX-matriz.e)/matriz.a;
            const dato = puntos.reduce((a,b)=>Math.abs(a.x-x)<=Math.abs(b.x-x)?a:b);
            mostrarTooltip(linea,dato);
        };
        linea.addEventListener("pointermove",mostrarCercano);
        linea.addEventListener("click",event=>{event.stopPropagation();mostrarCercano(event);});
        linea.addEventListener("pointerleave",event=>{if(event.pointerType!=="touch") tooltip.hidden=true;});
    }
}
function actualizarTooltips(visible, ajustes) {
    tooltip.hidden=true;
    for (const {nodo,dato} of accesos) {
        if (!dato.elemento) {
            nodo.style.display=visible[dato.serie] ? "" : "none";
            nodo.setAttribute("transform",`translate(${ajustes[dato.serie] || 0} 0)`);
        }
        nodo.setAttribute("tabindex",visible[dato.serie] ? "0" : "-1");
    }
}
document.addEventListener("click",()=>{tooltip.hidden=true;});
document.addEventListener("keydown",event=>{if(event.key==="Escape") tooltip.hidden=true;});
document.addEventListener("scroll",()=>{tooltip.hidden=true;},true);
