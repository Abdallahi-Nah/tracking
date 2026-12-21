import { useEffect, useMemo, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import { describe } from "./cities";
import { seaRoute, pointAt } from "./routes";

// المعالج (worker) يُنسخ إلى public عند البناء، حتى يعمل في الإنتاج على Vercel
maplibregl.setWorkerUrl("/maplibre-gl-worker.mjs");

const AR = {
  "empty out": "خروج الحاوية فارغة",
  "full in": "دخول الحاوية مشحونة",
  "full out": "خروج الحاوية مشحونة",
  "empty in": "إعادة الحاوية فارغة",
  "vessel loaded": "تحميل على السفينة",
  "vessel discharged": "تفريغ من السفينة",
  "vessel departed": "مغادرة السفينة",
  "vessel arrived": "وصول السفينة",
  "vessel berthed": "رسو السفينة",
  "transshipment arrived": "وصول إلى ميناء الترانزيت",
  "transshipment discharged": "تفريغ في ميناء الترانزيت",
  "transshipment loaded": "تحميل في ميناء الترانزيت",
  "transshipment departed": "مغادرة ميناء الترانزيت",
  "gate in": "دخول البوابة",
  "gate out": "خروج من البوابة",
  loaded: "تم التحميل",
  discharged: "تم التفريغ",
  available: "متاحة للاستلام",
  delivered: "تم التسليم",
  "on ship": "في البحر",
  new: "جديدة",
  unknown: "غير معروف",
};

// أسماء الموانئ (الأكثر شيوعاً). غير الموجود يبقى كما هو.
const PLACES = {
  tianjinxingang: "ميناء تيانجين شينغانغ",
  tianjin: "تيانجين",
  shanghai: "شنغهاي",
  nouakchott: "نواكشوط",
  ningbo: "نينغبو",
  qingdao: "تشينغداو",
  shenzhen: "شنتشن",
  guangzhou: "قوانغتشو",
  singapore: "سنغافورة",
  "port said": "بورسعيد",
  algeciras: "الجزيرة الخضراء",
  tangier: "طنجة",
  casablanca: "الدار البيضاء",
  dakar: "داكار",
  rotterdam: "روتردام",
  hamburg: "هامبورغ",
  antwerp: "أنتويرب",
  valencia: "فالنسيا",
  jeddah: "جدة",
  dubai: "دبي",
};

function place(name = "") {
  const k = name.toLowerCase().replace(/\bpt\b|\bport\b/g, "").trim();
  const hit = Object.keys(PLACES).sort((a, b) => b.length - a.length).find((p) => k.includes(p));
  return hit ? PLACES[hit] : name;
}

function tr(label = "") {
  const est = label.includes("(estimated)") || label.includes("(planned)");
  const key = label.replace(/\s*\((estimated|planned)\)/, "").trim().toLowerCase();
  return (AR[key] || label) + (est ? " (متوقع)" : "");
}

function fmt(d) {
  return d ? new Date(d).toLocaleString("ar-EG-u-nu-latn", { dateStyle: "medium", timeStyle: "short", hour12: false }) : "";
}

function fmtDate(d) {
  return d ? new Date(d).toLocaleDateString("ar-EG-u-nu-latn", { dateStyle: "medium" }) : "";
}

function fmtTime(d) {
  return d ? new Date(d).toLocaleTimeString("ar-EG-u-nu-latn", { timeStyle: "short", hour12: false }) : "";
}

function popup(lines) {
  const el = document.createElement("div");
  el.dir = "rtl";
  el.style.fontFamily = "sans-serif";
  lines.filter(Boolean).forEach((t, i) => {
    const d = document.createElement(i === 0 ? "b" : "div");
    d.textContent = t;
    el.appendChild(d);
  });
  return new maplibregl.Popup({ offset: 30 }).setDOMContent(el);
}

const fc = (coords) => ({
  type: "FeatureCollection",
  features: coords.length >= 2 ? [{ type: "Feature", geometry: { type: "LineString", coordinates: coords } }] : [],
});

function RouteMap({ current, dest, pastPath, pos, ahead }) {
  const box = useRef(null);
  const st = useRef({});
  const props = useRef();
  props.current = { current, dest, pastPath, pos, ahead };

  // رسم الخريطة مرة واحدة لكل حاوية
  useEffect(() => {
    const { current, dest, pos } = props.current;
    const map = new maplibregl.Map({
      container: box.current,
      style: "https://tiles.openfreemap.org/styles/liberty",
      center: pos,
      zoom: 3,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-left");
    const s = st.current;
    s.map = map;
    s.green = new maplibregl.Marker({ color: "#16a34a", className: "hop" }).setLngLat(pos).addTo(map);
    const ship = document.createElement("span");   // 🚢 بجوار السهم الأخضر
    ship.className = "ship";
    ship.innerHTML = `<svg viewBox="0 0 32 32" width="32" height="32" aria-hidden="true">
      <circle cx="16" cy="16" r="15" fill="#fff" stroke="#cbd5e1" stroke-width="1.5"/>
      <rect x="8" y="12" width="5" height="5" rx="1" fill="#ef4444"/>
      <rect x="13.5" y="12" width="5" height="5" rx="1" fill="#f59e0b"/>
      <rect x="19" y="10" width="5" height="7" rx="1" fill="#1e3a8a"/>
      <path d="M5 18h22l-3.5 6.5h-15z" fill="#2563eb"/>
      <path d="M4 27c2.5 0 2.5-1.6 5-1.6S11.5 27 14 27s2.5-1.6 5-1.6 2.5 1.6 5 1.6 2.5-1.6 4-1.6" fill="none" stroke="#38bdf8" stroke-width="1.6" stroke-linecap="round"/>
    </svg>`;
    s.green.getElement().appendChild(ship);
    s.tag = document.createElement("div");   // اسم المدينة فوق السهم الأخضر
    s.tag.className = "geo-tag";
    s.green.getElement().appendChild(s.tag);
    s.setTag = (p) => { s.tag.innerHTML = describe(p[0], p[1], props.current.ahead).map((x, i) => `<${i ? "small" : "b"}>${x}</${i ? "small" : "b"}>`).join(""); };
    s.setTag(pos);
    s.red = dest && dest !== current
      ? new maplibregl.Marker({ color: "#dc2626" }).setLngLat([dest.lng, dest.lat]).addTo(map)
      : null;

    // ضبط الإطار ليشمل السهمين (الأخضر والأحمر) على أي حجم شاشة
    s.fit = () => {
      const { current, dest, pos, ahead } = props.current;
      if (!dest || dest === current) return;
      const all = [pos, ...ahead];
      const w = box.current.clientWidth;
      const pad = Math.max(24, Math.min(60, Math.round(w * 0.12)));
      map.resize();
      map.fitBounds(
        [[Math.min(...all.map((p) => p[0])), Math.min(...all.map((p) => p[1]))],
         [Math.max(...all.map((p) => p[0])), Math.max(...all.map((p) => p[1]))]],
        { padding: { top: pad, bottom: pad, left: pad, right: pad + 40 }, maxZoom: 6, duration: 0 },
      );
    };
    s.moved = false;
    ["dragstart", "zoomstart"].forEach((ev) =>
      map.on(ev, (e) => { if (e.originalEvent) s.moved = true; }),
    );
    s.fit();
    // إعادة الضبط عندما يتغير حجم الحاوية (تدوير الهاتف، اكتمال التخطيط) ما لم يحرّك المستخدم الخريطة
    s.ro = new ResizeObserver(() => { if (!s.moved) s.fit(); });
    s.ro.observe(box.current);

    map.on("load", () => {
      // كل الأسماء بالعربية (مع الاسم الأصلي إذا لا توجد ترجمة)
      map.getStyle().layers.forEach((l) => {
        if (l.type === "symbol" && l.layout && l.layout["text-field"]) {
          map.setLayoutProperty(l.id, "text-field", [
            "case",
            ["any", ["==", ["get", "name:en"], "Israel"], ["==", ["get", "name"], "Israel"]], "غزة",
            ["coalesce", ["get", "name:ar"], ["get", "name_ar"], ["get", "name"]],
          ]);
        }
      });
      map.addSource("past", { type: "geojson", data: fc([]) });
      map.addLayer({ id: "past", type: "line", source: "past", paint: { "line-color": "#16a34a", "line-width": 3 } });
      map.addSource("link", { type: "geojson", data: fc([]) });
      map.addLayer({ id: "link", type: "line", source: "link", paint: { "line-color": "#2563eb", "line-width": 3, "line-dasharray": [2, 2] } });
      s.ready = true;
      s.sync();
      if (!s.moved) s.fit();
    });

    s.sync = () => {
      const { current, dest, pastPath, pos, ahead } = props.current;
      if (!s.ready) return;
      map.getSource("past").setData(fc([...pastPath.map((p) => [p[1], p[0]]), pos]));
      map.getSource("link").setData(fc(dest && dest !== current ? [pos, ...ahead] : []));
    };

    return () => {
      cancelAnimationFrame(s.raf);
      s.ro && s.ro.disconnect();
      map.remove();
      st.current = {};
    };
  }, []);

  // تحديث البيانات: النوافذ المنبثقة وموقع الوجهة
  useEffect(() => {
    const s = st.current;
    if (!s.map) return;
    s.green.setPopup(popup(["📍 الموقع الحالي (تقديري)", place(current.location), tr(current.label)]));
    if (s.red && dest) {
      s.red.setLngLat([dest.lng, dest.lat]);
      s.red.setPopup(popup(["🏁 ميناء الوصول", place(dest.location), fmt(dest.occurred_at)]));
    }
    s.sync && s.sync();
  }, [current, dest, pastPath, ahead]);

  // تحريك السهم الأخضر بسلاسة إلى الموقع الجديد
  useEffect(() => {
    const s = st.current;
    if (!s.green) return;
    const from = s.green.getLngLat();
    const [lng, lat] = pos;
    cancelAnimationFrame(s.raf);
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 1500);
      s.green.setLngLat([from.lng + (lng - from.lng) * k, from.lat + (lat - from.lat) * k]);
      if (k < 1) s.raf = requestAnimationFrame(step);
      else s.setTag && s.setTag([lng, lat]);
    };
    s.raf = requestAnimationFrame(step);
    s.sync && s.sync();
  }, [pos[0], pos[1]]);

  return <div ref={box} dir="ltr" className="map" />;
}

export default function App() {
  const [number, setNumber] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [phone, setPhone] = useState("");
  const [msg, setMsg] = useState("");
  const [updated, setUpdated] = useState(null);
  const [loading, setLoading] = useState(false);
  const [now, setNow] = useState(Date.now());

  // تحديث الوقت كل 10 ثوانٍ (لتحريك الموقع التقديري)
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 10000);
    return () => clearInterval(id);
  }, []);

  // إعادة جلب البيانات من شركة الشحن كل 60 ثانية
  useEffect(() => {
    if (!data) return;
    const id = setInterval(async () => {
      try {
        const r = await fetch(`/api/track/${encodeURIComponent(data.number)}?refresh=1`);
        if (r.ok) { setData(await r.json()); setUpdated(Date.now()); }
      } catch { /* نحتفظ بآخر بيانات */ }
    }, 60000);
    return () => clearInterval(id);
  }, [data?.number]);

  async function search(e) {
    e.preventDefault();
    setError(""); setData(null); setMsg(""); setLoading(true);
    try {
      const r = await fetch(`/api/track/${encodeURIComponent(number.trim())}`);
      if (!r.ok) return setError("الرقم غير موجود، أو لم تصل بياناته بعد. حاول بعد دقائق.");
      setData(await r.json());
      setUpdated(Date.now());
    } catch {
      setError("تعذر الاتصال بالخادم");
    } finally {
      setLoading(false);
    }
  }

  async function subscribe() {
    const r = await fetch("/api/alerts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ number: data.number, phone }),
    });
    setMsg(r.ok ? "تم تفعيل تنبيه واتساب ✅" : "حدث خطأ");
  }

  async function openTelegram() {
    const info = await fetch("/api/telegram/info").then((r) => r.json()).catch(() => ({}));
    if (!info.username) return setMsg("تنبيه تيليغرام غير مفعّل بعد");
    window.open(`https://t.me/${info.username}?start=${encodeURIComponent(data.number)}`, "_blank", "noopener");
    setMsg("افتح تيليغرام واضغط «Start» لتفعيل التنبيه");
  }

  const { current, dest, pastPath } = useMemo(() => {
    const points = (data?.events || []).filter((e) => e.lat != null && e.lng != null);
    const isFuture = (e) => /\((estimated|planned)\)/.test(e.label);
    const past = points.filter((e) => !isFuture(e));
    return {
      current: past[past.length - 1],
      dest: [...points].reverse().find((e) => isFuture(e) && /arriv/i.test(e.label)) || points[points.length - 1],
      pastPath: past.map((p) => [p.lat, p.lng]),
    };
  }, [data]);

  // مسار بحري تقديري من آخر حدث فعلي إلى ميناء الوصول
  const route = useMemo(() => (current && dest && dest !== current
    ? seaRoute([current.lng, current.lat], [dest.lng, dest.lat]) : null), [current, dest]);

  // الموقع التقديري على المسار البحري حسب الوقت بين آخر حدث والوصول المتوقع
  const { pos, ahead } = useMemo(() => {
    if (!current) return { pos: null, ahead: [] };
    const base = [current.lng, current.lat];
    if (!route || !current.occurred_at || !dest.occurred_at) return { pos: base, ahead: route ? route.slice(1) : [] };
    const t0 = new Date(current.occurred_at).getTime();
    const t1 = new Date(dest.occurred_at).getTime();
    const k = t1 > t0 ? Math.min(1, Math.max(0, (now - t0) / (t1 - t0))) : 0;
    const { pos, idx } = pointAt(route, k);
    return { pos, ahead: route.slice(idx + 1) };
  }, [current, dest, route, now]);

  const badge = /deliver|available/i.test(data?.status || "") ? "ok" : /unknown|new/i.test(data?.status || "") ? "idle" : "";
  const events = [...(data?.events || [])].reverse();
  const lastActual = events.find((e) => !/\((estimated|planned)\)/.test(e.label));

  return (
    <div dir="rtl">
      <header className="hero">
        <div className="brand"><span className="logo">📦</span><span>تتبع الحاويات</span></div>
        <p className="sub">أدخل رقم الحاوية لمعرفة مكانها ووقت وصولها</p>
        <form className="search" onSubmit={search}>
          <input value={number} onChange={(e) => setNumber(e.target.value)}
            placeholder="رقم الحاوية أو بوليصة الشحن" dir="rtl" autoCapitalize="characters" />
          <button disabled={loading}>{loading ? "..." : "تتبع"}</button>
        </form>
      </header>

      <main className="wrap">
        {error && <div className="alert">{error}</div>}
        {!data && !error && !loading && <div className="card empty">🚢 ابدأ بإدخال رقم الحاوية في الأعلى</div>}
        {loading && <div className="card empty">جارٍ البحث ...</div>}

        {data && (
          <>
            <section className="card status">
              <div>
                <span className="num">{data.number}</span>{" "}
                <span className={`badge ${badge}`}>{tr(data.status)}</span>
              </div>
              <div className="stats">
                <div className="stat"><small>تاريخ الوصول المتوقع</small><b>{fmtDate(data.eta) || "غير معروف"}</b></div>
                <div className="stat"><small>الساعة</small><b>{fmtTime(data.eta) || "-"}</b></div>
              </div>
            </section>

            <div className="grid">
              <section className="card">
                {current && pos && (
                  <RouteMap key={data.number} current={current} dest={dest} pastPath={pastPath} pos={pos} ahead={ahead} />
                )}
                <p className="note">
                  آخر تحديث: {updated ? new Date(updated).toLocaleTimeString("ar-EG-u-nu-latn", { hour12: false }) : "-"} · يتم التحديث كل دقيقة · الموقع والمسار البحري تقديريان
                </p>
              </section>

              <div className="side">
                <section className="card">
                  <h3>السجل</h3>
                  <ul className="timeline">
                    {events.map((e, i) => {
                      const future = /\((estimated|planned)\)/.test(e.label);
                      return (
                        <li key={i} className={future ? "future" : e === lastActual ? "now" : "done"}>
                          <span className="dot" />
                          <b>{tr(e.label)}</b>
                          <small>{place(e.location)} · {fmt(e.occurred_at)}</small>
                        </li>
                      );
                    })}
                  </ul>
                </section>

                <section className="card">
                  <h3>التنبيهات</h3>
                  <button className="tg" onClick={openTelegram}>✈️ تنبيه عبر تيليغرام</button>
                  <h4 className="alt">أو عبر واتساب</h4>
                  <div className="wa">
                    <input value={phone} onChange={(e) => setPhone(e.target.value)}
                      placeholder="22212345678" inputMode="tel" />
                    <button onClick={subscribe}>تفعيل</button>
                  </div>
                  {msg && <p className="ok-msg">{msg}</p>}
                </section>
              </div>
            </div>
          </>
        )}
      </main>
      <footer>تتبع الحاويات · البيانات من شركات الشحن</footer>
    </div>
  );
}
