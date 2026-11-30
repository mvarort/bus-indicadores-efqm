"use strict";

// PNG RGBA sin cuantización: filtros por fila y DEFLATE antes de reducir píxeles.
const PNG_OBJETIVO = 4_450_000;
function crc32(bytes) {
    let crc = 0xffffffff;
    for (const byte of bytes) {
        crc ^= byte;
        for (let j = 0; j < 8; j++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
    }
    return (crc ^ 0xffffffff) >>> 0;
}
function bloquePng(tipo, datos) {
    const bloque = new Uint8Array(datos.length + 12);
    const vista = new DataView(bloque.buffer);
    vista.setUint32(0, datos.length);
    bloque.set(new TextEncoder().encode(tipo), 4);
    bloque.set(datos, 8);
    vista.setUint32(bloque.length - 4, crc32(bloque.subarray(4, bloque.length - 4)));
    return bloque;
}
function filtrarRgba(datos, ancho, alto) {
    const paso = ancho * 4;
    const salida = new Uint8Array((paso + 1) * alto);
    for (let y = 0; y < alto; y++) {
        const inicio = y * paso;
        const sub = new Uint8Array(paso);
        let costeSub = 0, costePlano = 0;
        for (let x = 0; x < paso; x++) {
            const valor = datos[inicio + x];
            sub[x] = (valor - (x >= 4 ? datos[inicio + x - 4] : 0)) & 255;
            costeSub += Math.min(sub[x], 256 - sub[x]);
            costePlano += Math.min(valor, 256 - valor);
        }
        const destino = y * (paso + 1);
        salida[destino] = costeSub < costePlano ? 1 : 0;
        salida.set(costeSub < costePlano ? sub : datos.subarray(inicio, inicio + paso), destino + 1);
    }
    return salida;
}
async function comprimirPng(lienzo) {
    const {width: ancho, height: alto} = lienzo;
    const rgba = lienzo.getContext("2d").getImageData(0, 0, ancho, alto).data;
    const flujo = new Blob([filtrarRgba(rgba, ancho, alto)]).stream()
        .pipeThrough(new CompressionStream("deflate"));
    const comprimido = new Uint8Array(await new Response(flujo).arrayBuffer());
    const cabecera = new Uint8Array(13);
    const vista = new DataView(cabecera.buffer);
    vista.setUint32(0, ancho); vista.setUint32(4, alto);
    cabecera[8] = 8; cabecera[9] = 6;
    return new Blob([new Uint8Array([137,80,78,71,13,10,26,10]),
        bloquePng("IHDR", cabecera), bloquePng("IDAT", comprimido),
        bloquePng("IEND", new Uint8Array())], {type: "image/png"});
}
async function exportarPngLimitado(lienzo, imagen) {
    while (true) {
        const normal = await new Promise(resolve => lienzo.toBlob(resolve, "image/png"));
        if (!normal) throw new Error("PNG vacío");
        let png = normal;
        if (typeof CompressionStream !== "undefined") {
            try {
                const optimizado = await comprimirPng(lienzo);
                if (optimizado.size < png.size) png = optimizado;
            } catch {
                // Algunos motores exponen la API sin admitir este formato.
                // La salida nativa conserva la comprobación de tamaño.
            }
        }
        if (png.size <= PNG_OBJETIVO) return png;
        if (lienzo.width < 800) throw new Error("Tamaño insuficiente para una exportación legible");
        lienzo.width = Math.floor(lienzo.width * .9);
        lienzo.height = Math.round(lienzo.width * 1480 / 3200);
        lienzo.getContext("2d").drawImage(imagen, 0, 0, lienzo.width, lienzo.height);
    }
}
if (typeof module !== "undefined") module.exports = {filtrarRgba, bloquePng, crc32, comprimirPng, exportarPngLimitado, PNG_OBJETIVO};
