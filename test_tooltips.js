"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");

function entorno() {
    const nodo = () => ({hidden:true,style:{},events:{},attrs:{},offsetWidth:200,offsetHeight:70,
        setAttribute(k,v){this.attrs[k]=v;},
        addEventListener(k,fn){this.events[k]=fn;},
        getBoundingClientRect(){return {x:100,y:200,width:20,height:30};}});
    const barra=nodo(), panel=nodo(), eventos={};
    const contexto={Intl,innerWidth:900,innerHeight:700,
        document:{createElement:()=>panel,body:{append(){}},addEventListener:(k,f)=>eventos[k]=f},
        grafica:{querySelector:selector=>selector.includes("barra")?barra:null},
        geometria:{tooltips:[{serie:"bus_actual",year:2025,valor:350602,nombre:"Resultado BUS",unidad:"Préstamos",extra:"",elemento:"serie-bus_actual-barra-2025"}]}};
    runInNewContext(readFileSync("tooltips.js","utf8"),contexto);
    contexto.instalarTooltips();
    return {contexto,barra,panel,eventos};
}
test("El tooltip permanece tras pulsación táctil y se cierra al pulsar fuera",()=>{
    const {barra,panel,eventos}=entorno();
    let detenido=false;
    barra.events.click({stopPropagation(){detenido=true;}});
    assert.equal(detenido,true);
    assert.equal(panel.hidden,false);
    barra.events.pointerleave({pointerType:"touch"});
    assert.equal(panel.hidden,false);
    assert.match(panel.textContent,/350\.602 Préstamos/);
    eventos.click();
    assert.equal(panel.hidden,true);
});
test("Hover, foco de teclado y Escape conservan el comportamiento esperado",()=>{
    const {barra,panel,eventos,contexto}=entorno();
    barra.events.pointerenter();
    assert.equal(panel.hidden,false);
    barra.events.pointerleave({pointerType:"mouse"});
    assert.equal(panel.hidden,true);
    barra.events.focus();
    assert.equal(panel.hidden,false);
    eventos.keydown({key:"Escape"});
    assert.equal(panel.hidden,true);
    contexto.actualizarTooltips({bus_actual:false},{});
    assert.equal(barra.attrs.tabindex,"-1");
});
