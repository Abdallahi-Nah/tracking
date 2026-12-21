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

const ms = (d) => (d ? new Date(d).getTime() : NaN);
const same = (a, b) => (a || "").trim().toLowerCase() === (b || "").trim().toLowerCase();

// المقاطع بين الموانئ: من آخر حدث فعلي عبر الموانئ المخططة (إن وُجدت) إلى ميناء الوصول.
// كل مقطع: { route: [[lng,lat],...], t0: وقت المغادرة, t1: وقت الوصول }
export function buildLegs(current, events, dest) {
  const stops = [{ name: current.location, lng: current.lng, lat: current.lat, arr: NaN, dep: NaN }];
  for (const e of events) {
    if (e.lat == null || e.lng == null || !/\((estimated|planned)\)/.test(e.label)) continue;
    let s = stops[stops.length - 1];
    if (!same(s.name, e.location)) {
      s = { name: e.location, lng: e.lng, lat: e.lat, arr: NaN, dep: NaN };
      stops.push(s);
    }
    if (/arriv/i.test(e.label) && Number.isNaN(s.arr)) s.arr = ms(e.occurred_at);
    if (/depart/i.test(e.label)) s.dep = ms(e.occurred_at);
  }
  // لا ميناء مخطط (مثل بيانات Terminal49): نكتفي بميناء الوصول
  if (stops.length === 1 && dest) stops.push({ name: dest.location, lng: dest.lng, lat: dest.lat, arr: ms(dest.occurred_at), dep: NaN });
  const t = ms(current.occurred_at);
  const legs = [];
  for (let i = 1; i < stops.length; i++) {
    const a = stops[i - 1], b = stops[i];
    const t0 = !Number.isNaN(a.dep) ? a.dep : i === 1 ? t : a.arr;
    const t1 = !Number.isNaN(b.arr) ? b.arr : b.dep;
    legs.push({ route: seaRoute([a.lng, a.lat], [b.lng, b.lat]), t0, t1 });
  }
  return legs;
}

// الموقع الآن على المقاطع + ما تبقى من المسار (ahead) + ما قُطع منه (behind)
export function positionAt(legs, now) {
  const rest = (from) => legs.slice(from).flatMap((l, i) => (i === 0 ? l.route.slice(1) : l.route));
  const before = (n) => legs.slice(0, n).flatMap((l, j) => (j === 0 ? l.route : l.route.slice(1)));
  if (!legs.length) return { pos: null, ahead: [], behind: [] };
  for (let i = 0; i < legs.length; i++) {
    const { route, t0, t1 } = legs[i];
    if (Number.isNaN(t0) || Number.isNaN(t1) || t1 <= t0) {   // بلا أوقات: نقف عند بداية المقطع
      return { pos: route[0], ahead: rest(i), behind: before(i) };
    }
    if (now < t0) return { pos: route[0], ahead: [...route.slice(1), ...rest(i + 1)], behind: before(i) };   // ينتظر في الميناء
    if (now <= t1) {
      const { pos, idx } = pointAt(route, (now - t0) / (t1 - t0));
      return {
        pos,
        ahead: [...route.slice(idx + 1), ...rest(i + 1)],
        behind: [...before(i), ...route.slice(i === 0 ? 0 : 1, idx + 1), pos],
      };
    }
  }
  const last = legs[legs.length - 1].route;
  return { pos: last[last.length - 1], ahead: [], behind: before(legs.length) };
}
