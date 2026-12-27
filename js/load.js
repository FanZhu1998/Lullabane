// Fetching with honest progress, and unpacking. sizes.js lists what every file weighs.
import { SIZES } from './sizes.js';
const TY = {
  uint16: Uint16Array,
  int16: Int16Array,
  uint8: Uint8Array,
  int8: Int8Array,
  float32: Float32Array,
  float16: Uint16Array,
  uint32: Uint32Array,
};

export class Loader {
  constructor() {
    this.done = {};
  }

  /** what share of these files has arrived */
  progress(list) {
    let a = 0,
      b = 0;
    for (const u of list) {
      const s = SIZES[u] || 1;
      b += s;
      a += Math.min(s, this.done[u] || 0);
    }
    return b ? a / b : 1;
  }

  async bytes(u) {
    for (let k = 0; ; k++) {
      try {
        const r = await fetch(u);
        if (!r.ok) throw new Error(u + ' ' + r.status);
        if (!r.body || !r.body.getReader) {
          const b = await r.arrayBuffer();
          this.done[u] = SIZES[u] || b.byteLength;
          return b;
        }
        const rd = r.body.getReader(),
          parts = [];
        let n = 0;
        for (;;) {
          const { done, value } = await rd.read();
          if (done) break;
          parts.push(value);
          n += value.length;
          this.done[u] = n;
        }
        const o = new Uint8Array(n);
        let i = 0;
        for (const p of parts) {
          o.set(p, i);
          i += p.length;
        }
        this.done[u] = SIZES[u] || n;
        return o.buffer;
      } catch (e) {
        if (k > 1) throw e;
        await new Promise(ok => setTimeout(ok, 600 * (k + 1)));
      }
    }
  }

  /** a mesh file: `export const NAME={json};` then `export const NAME_data="base64";`. Returns [description, buffer]. */
  async module(u) {
    const t = new TextDecoder().decode(await this.bytes(u)),
      a = t.indexOf('=') + 1,
      b = t.indexOf(';\n', a),
      meta = JSON.parse(t.slice(a, b));
    const s = atob(t.slice(t.indexOf('"', b) + 1, t.lastIndexOf('"'))),
      z = new Uint8Array(s.length);
    for (let i = 0; i < z.length; i++) z[i] = s.charCodeAt(i);
    return [meta, meta.z ? undo(await inflate(z, meta.size), meta) : z.buffer];
  }

  async image(u) {
    const blob = new Blob([await this.bytes(u)], { type: 'image/webp' });
    return { u, blob, url: URL.createObjectURL(blob) };
  }
}

/** pack.py stored each component as zigzag differences between neighbours, low bytes before high bytes */
function undo(u8, meta) {
  const buf = u8.byteOffset ? u8.slice().buffer : u8.buffer;
  for (const k in meta.z) {
    const st = meta.z[k],
      [off, n, t] = meta.arrays[k],
      out = new TY[t](buf, off, n),
      w = out.BYTES_PER_ELEMENT,
      src = new Uint8Array(buf, off, n * w).slice(),
      rows = n / st;
    for (let c = 0; c < st; c++) {
      let acc = 0,
        i = c * rows,
        j = c;
      for (let r = 0; r < rows; r++, i++, j += st) {
        let q = src[i];
        if (w > 1) q |= src[i + n] << 8;
        if (w > 2) q |= (src[i + 2 * n] << 16) | (src[i + 3 * n] << 24);
        acc = (acc + ((q >>> 1) ^ -(q & 1))) | 0;
        out[j] = acc;
      }
    }
  }
  return buf;
}

async function inflate(z, size) {
  if (typeof DecompressionStream === 'function')
    try {
      const o = new Uint8Array(await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
      if (o.length === size) return o;
    } catch (e) {
      /* older browsers: do it by hand */
    }
  return inflateSlow(z, size);
}

/** RFC 1951, for browsers without DecompressionStream */
export function inflateSlow(z, size) {
  const out = new Uint8Array(size);
  let p = 2,
    bit = 0,
    hold = 0,
    o = 0;
  const need = n => {
      while (bit < n) {
        hold |= z[p++] << bit;
        bit += 8;
      }
    },
    bits = n => {
      if (!n) return 0;
      need(n);
      const v = hold & ((1 << n) - 1);
      hold >>>= n;
      bit -= n;
      return v;
    };
  const tree = L => {
    const cnt = new Uint16Array(16),
      off = new Uint16Array(16),
      sym = new Uint16Array(L.length);
    for (const l of L) cnt[l]++;
    cnt[0] = 0;
    for (let i = 1; i < 16; i++) off[i] = off[i - 1] + cnt[i - 1];
    L.forEach((l, i) => {
      if (l) sym[off[l]++] = i;
    });
    return { cnt, sym };
  };
  const read = T => {
    let code = 0,
      first = 0,
      idx = 0;
    for (let l = 1; l < 16; l++) {
      need(1);
      code |= hold & 1;
      hold >>>= 1;
      bit--;
      const c = T.cnt[l];
      if (code - c < first) return T.sym[idx + code - first];
      idx += c;
      first = (first + c) << 1;
      code <<= 1;
    }
    throw new Error('inflate');
  };
  const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258],
    LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DB = [
      1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577,
    ],
    DX = DB.map((_, i) => (i < 2 ? 0 : (i >> 1) - 1));
  for (let last = 0; !last; ) {
    last = bits(1);
    const type = bits(2);
    let lit, dist;
    if (type === 0) {
      hold = bit = 0;
      const n = z[p] | (z[p + 1] << 8);
      p += 4;
      out.set(z.subarray(p, p + n), o);
      p += n;
      o += n;
      continue;
    }
    if (type === 1) {
      const L = [];
      for (let i = 0; i < 288; i++) L.push(i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8);
      lit = tree(L);
      dist = tree(new Array(30).fill(5));
    } else {
      const nl = bits(5) + 257,
        nd = bits(5) + 1,
        nc = bits(4) + 4,
        C = new Array(19).fill(0);
      for (let i = 0; i < nc; i++) C[[16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15][i]] = bits(3);
      const T = tree(C),
        L = [];
      while (L.length < nl + nd) {
        const s = read(T);
        if (s < 16) L.push(s);
        else {
          const v = s === 16 ? L[L.length - 1] : 0;
          for (let n = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); n--; ) L.push(v);
        }
      }
      lit = tree(L.slice(0, nl));
      dist = tree(L.slice(nl));
    }
    for (;;) {
      const s = read(lit);
      if (s < 256) out[o++] = s;
      else if (s === 256) break;
      else {
        const n = LB[s - 257] + bits(LX[s - 257]),
          q = read(dist),
          d = DB[q] + bits(DX[q]);
        for (let i = 0; i < n; i++, o++) out[o] = out[o - d];
      }
    }
  }
  return out;
}
