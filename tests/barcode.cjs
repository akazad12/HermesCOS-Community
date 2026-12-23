const assert = require("node:assert/strict");
const fs = require("node:fs");
require("../hermes_community/web/barcode.js");
global.window = {};
const {scan, validCode} = global.HermesBarcode;
const {products} = JSON.parse(fs.readFileSync("hermes_community/demo/fixtures.json", "utf8"));
const code = products[0].code;
const runs = ["3211","2221","2122","1411","1132","1231","1114","1312","1213","3112"];
const encoded = "111" + [...code.slice(0,4)].map(d => runs[d]).join("") +
  "11111" + [...code.slice(4)].map(d => runs[d]).join("") + "111";
const line = Array(36).fill(255);
for (const [i, n] of [...encoded].entries()) line.push(...Array(4*Number(n)).fill(i%2 === 0 ? 0 : 255));
line.push(...Array(36).fill(255));

function canvas(line, height) {
  return {width:line.length, height, getContext:()=>({getImageData:()=>{
    const rgba = line.flatMap(px=>[px,px,px,255]);
    return {data:Uint8ClampedArray.from(Array.from({length:height},()=>rgba).flat())};
  }})};
}
(async()=>{
  for (const row of products) assert(validCode(row.code));
  assert(!validCode(code.slice(0,-1) + (Number(code.at(-1))+1)%10));
  assert.equal(await scan(canvas(line,40)),code);
  assert.equal(await scan(canvas([...line].reverse(),40)),code);
  assert.equal(await scan(canvas(Array(300).fill(255),40)),undefined);
  console.log("PASS barcode checksums, synthetic raster, reversed raster and blank image");
})().catch(error=>{console.error(error);process.exitCode=1;});
