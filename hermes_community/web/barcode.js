"use strict";
(() => {
  function validCode(code) {
    if (typeof code!=="string" || !/^(?:\d{8}|\d{12,14})$/.test(code) || !/[1-9]/.test(code)) return false;
    return [...code].reverse().reduce((sum,n,i)=>sum+Number(n)*(i%2?3:1),0)%10 === 0;
  }
  // EAN encodes each digit in four alternating runs. Left-side parity
  // carries the leading EAN-13 digit. UPC-A is the zero-prefix case.
  const digits = ["3211","2221","2122","1411","1132","1231","1114","1312","1213","3112"];
  const parity = ["LLLLLL","LLGLGG","LLGGLG","LLGGGL","LGLLGG","LGGLLG","LGGGLL","LGLGLG","LGLGGL","LGGLGL"];
  function readSymbol(pattern, half) {
    const center = 3+half*4;
    if (!pattern.startsWith("111") || pattern.slice(center,center+5)!=="11111" || !pattern.endsWith("111")) return;
    let code="", left="";
    for (let i=0;i<2*half;i++) {
      const start=3+4*i+(i<half?0:5);
      const runs=pattern.slice(start,start+4);
      let digit=digits.indexOf(runs);
      if (i<half) {
        left+=digit<0?"G":"L";
        if (digit<0) digit=digits.indexOf([...runs].reverse().join(""));
      }
      if (digit<0) return;
      code+=digit;
    }
    if (half===4) {
      if (left!=="LLLL") return;
    } else {
      const first=parity.indexOf(left);
      if (first<0) return;
      if (first) code=first+code;
    }
    if (validCode(code)) return code;
  }
  function scanLine(gray, threshold) {
    const widths=[0]; // Light margin, dark bar, light space, ...
    for (const value of gray) {
      if ((value<threshold)!==Boolean((widths.length-1)%2)) widths.push(0);
      widths[widths.length-1]++;
    }
    const hits=new Set();
    for (const half of [4,6]) {
      const length=11+8*half;
      for (let i=1;i+length<widths.length;i+=2) {
        const margin=Math.min(widths[i-1],widths[i+length]);
        if (margin<8) continue;
        const runs=widths.slice(i,i+length);
        const unit=runs.reduce((a,b)=>a+b,0)/(11+14*half);
        if (unit<2 || margin<5*unit) continue;
        const normalized=runs.map(w=>Math.round(w/unit));
        if (normalized.some(w=>w<1 || w>4)) continue;
        const value=readSymbol(normalized.join(""),half) || readSymbol(normalized.reverse().join(""),half);
        if (value) hits.add(value);
      }
    }
    return hits;
  }
  function readPixels(canvas) {
    const {width,height}=canvas, ctx=canvas.getContext("2d");
    if (!ctx.getImageData) return;
    const {data}=ctx.getImageData(0,0,width,height);
    let code, matches=0;
    try {
      // Sample across both axes. A single line or conflicting readings never fill the draft.
      for (const vertical of [false,true]) {
        const gray=new Uint8Array(vertical?height:width);
        const extent=vertical?width:height, step=Math.max(1,Math.floor(extent/48));
        for (let y=Math.floor(step/2);y<extent;y+=step) {
          let min=255,max=0;
          for (let x=0;x<gray.length;x++) {
            const p=4*(vertical?x*width+y:y*width+x);
            // Read transparent barcode labels against white paper. Canvas returns
            // zero RGB for fully transparent gaps, the same as opaque black bars.
            const brightness=(data[p]+2*data[p+1]+data[p+2])>>2;
            const lum=255-Math.round((255-brightness)*data[p+3]/255);
            gray[x]=lum; min=Math.min(min,lum); max=Math.max(max,lum);
          }
          if (max-min<60) continue;
          for (const hit of scanLine(gray,(min+max)/2)) {
            if (code && code!==hit) return;
            code=hit; matches++;
          }
        }
      }
      if (matches>=3) return code;
    } finally { data.fill(0); }
  }
  async function scan(canvas) {
    const Detector=window.BarcodeDetector;
    if (Detector) {
      try {
        const formats=(await Detector.getSupportedFormats()).filter(f=>["ean_8","ean_13","upc_a"].includes(f));
        if (formats.length) {
          const hits=await new Detector({formats}).detect(canvas);
          if (hits.length) return hits.length===1 ? hits[0].rawValue : undefined;
        }
      } catch { /* Some browsers expose the detector without a working implementation. */ }
    }
    return readPixels(canvas);
  }
  globalThis.HermesBarcode = {validCode, scan};
})();
