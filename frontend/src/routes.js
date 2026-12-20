import searoute from "searoute-js";
import { km } from "./cities";

const pt = (c) => ({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: c } });

// مسار بحري تقديري بين نقطتين: [[lng, lat], ...]
export function seaRoute(a, b) {
  try {
    const r = searoute(pt(a), pt(b));
    const c = r?.geometry?.coordinates;
    if (c && c.length > 1) return [a, ...c, b];
  } catch { /* خط مستقيم عند الفشل */ }
  return [a, b];
}

// النقطة عند نسبة k من طول المسار، مع رقم المقطع الذي هي فيه
export function pointAt(route, k) {
  const seg = [];
  let total = 0;
  for (let i = 1; i < route.length; i++) {
    const d = km(route[i - 1][1], route[i - 1][0], route[i][1], route[i][0]);
    seg.push(d);
    total += d;
  }
  let want = total * k;
  for (let i = 0; i < seg.length; i++) {
    if (want <= seg[i] || i === seg.length - 1) {
      const f = seg[i] ? Math.min(1, want / seg[i]) : 0;
      const [x0, y0] = route[i], [x1, y1] = route[i + 1];
      return { pos: [x0 + (x1 - x0) * f, y0 + (y1 - y0) * f], idx: i };
    }
    want -= seg[i];
  }
  return { pos: route[0], idx: 0 };
}
