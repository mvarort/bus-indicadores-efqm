"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {inflateSync} = require("node:zlib");
const {comprimirPng, exportarPngLimitado, PNG_OBJETIVO, crc32} = require("./png.js");

test("PNG RGBA conserva exactamente los píxeles y los CRC", async () => {
    const width = 17, height = 9;
    const datos = Uint8Array.from({length: width * height * 4}, (_, i) => (i * 29) & 255);
    const lienzo = {width, height, getContext: () => ({getImageData: () => ({data: datos})})};
    const bytes = new Uint8Array(await (await comprimirPng(lienzo)).arrayBuffer());
    let comprimido;
    for (let offset = 8; offset < bytes.length;) {
        const n = new DataView(bytes.buffer).getUint32(offset);
        const tipo = new TextDecoder().decode(bytes.subarray(offset+4, offset+8));
        assert.equal(crc32(bytes.subarray(offset+4, offset+8+n)), new DataView(bytes.buffer).getUint32(offset+8+n));
        if (tipo === "IDAT") comprimido = bytes.subarray(offset+8, offset+8+n);
        offset += n + 12;
    }
    const filtrado = inflateSync(comprimido), reconstruido = new Uint8Array(datos.length);
    for (let y=0; y<height; y++) {
        const paso = width*4, offset = y*(paso+1), filtro = filtrado[offset];
        assert.ok(filtro === 0 || filtro === 1);
        for (let x=0; x<paso; x++) reconstruido[y*paso+x] =
            (filtrado[offset+1+x] + (filtro === 1 && x>=4 ? reconstruido[y*paso+x-4] : 0)) & 255;
    }
    assert.deepEqual(reconstruido, datos);
});

test("El PNG se optimiza sin reducir dimensiones si cabe", async () => {
    const lienzo = {width: 32, height: 16,
        toBlob: callback => callback(new Blob([new Uint8Array(PNG_OBJETIVO+1)])),
        getContext: () => ({getImageData: () => ({data: new Uint8Array(32*16*4)})})};
    const png = await exportarPngLimitado(lienzo, {});
    assert.ok(png.size <= PNG_OBJETIVO);
    assert.equal(lienzo.width, 32);
});

test("Reduce dimensiones solo tras comparar ambas compresiones y comprueba cada salida", async () => {
    const original = global.CompressionStream;
    global.CompressionStream = undefined;
    try {
        let dibujados = 0;
        const lienzo = {width: 3200, height: 1480,
            toBlob: callback => callback(new Blob([new Uint8Array(dibujados < 2 ? PNG_OBJETIVO+1 : 4000)])),
            getContext: () => ({drawImage: () => dibujados++})};
        const png = await exportarPngLimitado(lienzo, {});
        assert.equal(dibujados, 2);
        assert.ok(png.size <= PNG_OBJETIVO);
        assert.equal(lienzo.width, 2592);
    } finally { global.CompressionStream = original; }
});
