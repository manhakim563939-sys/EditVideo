import React, { useEffect, useState } from "react";
import { AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, staticFile, useCurrentFrame } from "remotion";
import data from "./edits.json";
import { C, F, goldGrad, goldText } from "./theme";

const FPS = data.fps;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const pop = (t: number, at: number, d = 0.3) => interpolate(t, [at, at + d], [0, 1], { easing: Easing.out(Easing.back(1.6)), ...clamp });
type Edit = (typeof data.edits)["Penuh"];
type Ov = { k: string; s: number; e: number; n?: string; t?: string; at?: number[]; p?: number[] };

const useFonts = () => {
  const [h] = useState(() => delayRender("fonts"));
  useEffect(() => {
    Promise.all(["700 60px Montserrat", "800 60px Montserrat", "900 60px Montserrat", "700 60px Cinzel"].map((f) => document.fonts.load(f))).then(() => continueRender(h));
  }, [h]);
};

// Source footage: scaled from the top so the source's burned-in subtitles (y > 1720) fall off the frame.
const Footage: React.FC<{ from: number; len: number }> = ({ from, len }) => {
  const f = useCurrentFrame();
  const z = 1.14 + 0.025 * Math.sin((f / FPS) * 0.25);
  const fade = interpolate(f, [0, 4], [0.6, 1], clamp);
  return (
    <AbsoluteFill style={{ backgroundColor: "#000", overflow: "hidden" }}>
      <OffthreadVideo src={staticFile("main.mp4")} startFrom={Math.round(from * FPS)} endAt={Math.round((from + len) * FPS) + 2} muted
        style={{ width: 1080, height: 1920, objectFit: "cover", transform: `scale(${z})`, transformOrigin: "50% 0%", opacity: fade, filter: "saturate(1.06) contrast(1.04)" }} />
    </AbsoluteFill>
  );
};

const words = (s: string) => {
  const out: { w: string; g: boolean }[] = [];
  let g = false;
  for (const tok of s.split(" ")) {
    let w = tok;
    if (w.startsWith("*")) { g = true; w = w.slice(1); }
    const close = /\*[^a-zA-Z0-9]*$/.test(w);
    w = w.replace(/\*/g, "");
    out.push({ w, g });
    if (close) g = false;
  }
  return out;
};

const Caption: React.FC<{ text: string; t: number; len: number }> = ({ text, t, len }) => {
  const ws = words(text);
  const out = interpolate(t, [len - 0.12, len], [1, 0], clamp);
  return (
    <div style={{ position: "absolute", left: 70, right: 70, top: 1380, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "4px 16px", opacity: out }}>
      {ws.map((x, i) => {
        const p = pop(t, i * 0.05, 0.22);
        return (
          <span key={i} style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 60, lineHeight: 1.12, letterSpacing: -0.5, display: "inline-block", transform: `translateY(${(1 - p) * 24}px)`, opacity: Math.min(1, p * 1.6),
            ...(x.g ? { ...goldText, filter: "drop-shadow(0 4px 6px rgba(0,0,0,0.85))" } : { color: "#fff", textShadow: "0 4px 14px rgba(0,0,0,0.75), 0 0 3px rgba(0,0,0,0.9)" }) }}>{x.w}</span>
        );
      })}
    </div>
  );
};

const Chapter: React.FC<{ o: Ov; t: number }> = ({ o, t }) => {
  const p = pop(t, 0, 0.4);
  return (
    <div style={{ position: "absolute", left: 50, top: 120, display: "flex", alignItems: "center", gap: 14, transform: `translateX(${(1 - p) * -60}px)`, opacity: Math.min(1, p * 1.5) }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14, background: "rgba(8,38,30,0.88)", border: `3px solid ${C.gold}`, borderRadius: 999, padding: o.n ? "8px 26px 8px 8px" : "10px 26px", boxShadow: "0 10px 26px rgba(0,0,0,0.35)" }}>
        {o.n ? <div style={{ width: 54, height: 54, borderRadius: 27, background: goldGrad, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: F.kin, fontWeight: 900, fontSize: 32, color: C.ink }}>{o.n}</div> : null}
        <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 32, color: "#fff", letterSpacing: 1 }}>{o.t}</span>
      </div>
    </div>
  );
};

const Folds: React.FC<{ n: number; on: boolean }> = ({ n, on }) => (
  <svg width={120} height={56} viewBox="0 0 120 56" aria-hidden="true">
    <path d={Array.from({ length: n * 2 }, (_, i) => `${i === 0 ? "M" : "L"}${8 + (i * 104) / (n * 2 - 1)} ${i % 2 ? 48 : 8}`).join(" ")} fill="none" stroke={on ? C.ink : "#fff"} strokeWidth={5} strokeLinejoin="round" strokeLinecap="round" />
  </svg>
);

const Mult: React.FC<{ o: Ov; t: number }> = ({ o, t }) => {
  const items = [["KALI 2", "kain asas", 2], ["KALI 3", "dah okey", 3], ["KALI 4", "lebih cantik", 4]] as const;
  return (
    <div style={{ position: "absolute", left: 50, right: 50, top: 1060, display: "flex", gap: 18, justifyContent: "center" }}>
      {items.map(([a, b, n], i) => {
        const at = o.at![i];
        const p = pop(t, Math.max(0, at), 0.35);
        const on = t >= at;
        return (
          <div key={a} style={{ flex: 1, borderRadius: 26, padding: "16px 10px", background: on ? goldGrad : "rgba(8,38,30,0.85)", border: `3px solid ${on ? "#fff" : C.gold}`, display: "flex", flexDirection: "column", alignItems: "center", gap: 6, transform: `scale(${0.7 + 0.3 * p})`, opacity: Math.min(1, p * 1.5), boxShadow: "0 12px 28px rgba(0,0,0,0.4)" }}>
            <Folds n={n} on={on} />
            <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 40, color: on ? C.ink : "#fff" }}>{a}</span>
            <span style={{ fontFamily: F.kin, fontWeight: 700, fontSize: 24, color: on ? C.ink : C.goldLight }}>{b}</span>
          </div>
        );
      })}
    </div>
  );
};

const Price: React.FC<{ o: Ov; t: number }> = ({ o, t }) => {
  const items = [["BASIC", "RM30", "blackout · paling jimat"], ["MEDIUM", "RM39", "kain bertekstur"], ["PREMIUM", "RM48", "flowy · 5–6 tahun"]] as const;
  return (
    <div style={{ position: "absolute", left: 50, right: 50, top: 1000, display: "flex", gap: 16 }}>
      {items.map(([a, rm, note], i) => {
        const p = pop(t, Math.max(0, o.at![i]), 0.35);
        const pp = pop(t, Math.max(0, o.p![i]), 0.35);
        const prem = i === 2;
        return (
          <div key={a} style={{ flex: 1, borderRadius: 26, padding: "18px 12px", background: prem ? goldGrad : "rgba(8,38,30,0.88)", border: `3px solid ${prem ? "#fff" : C.gold}`, display: "flex", flexDirection: "column", alignItems: "center", gap: 4, transform: `translateY(${(1 - p) * 60}px)`, opacity: Math.min(1, p * 1.5), boxShadow: "0 12px 28px rgba(0,0,0,0.4)" }}>
            <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 34, color: prem ? C.ink : "#fff", letterSpacing: 1 }}>{a}</span>
            <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 56, lineHeight: 1.05, color: prem ? C.ink : C.goldLight, transform: `scale(${0.6 + 0.4 * pp})`, opacity: pp }}>{rm}</span>
            <span style={{ fontFamily: F.kin, fontWeight: 700, fontSize: 22, color: prem ? C.ink : "#fff", opacity: pp }}>semeter</span>
            <span style={{ fontFamily: F.kin, fontWeight: 700, fontSize: 21, color: prem ? C.ink : C.goldLight, textAlign: "center", marginTop: 4 }}>{note}</span>
          </div>
        );
      })}
    </div>
  );
};

const Size: React.FC<{ t: number }> = ({ t }) => {
  const p = pop(t, 0, 0.4);
  const box: React.CSSProperties = { background: "rgba(8,38,30,0.88)", border: `3px solid ${C.gold}`, borderRadius: 26, padding: "16px 28px", display: "flex", alignItems: "center", gap: 16, boxShadow: "0 12px 28px rgba(0,0,0,0.4)" };
  const ar = (v: boolean) => (
    <svg width={56} height={56} viewBox="0 0 48 48" aria-hidden="true"><g fill="none" stroke={C.goldLight} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round">
      {v ? <path d="M24 4v40M16 12l8-8 8 8M16 36l8 8 8-8" /> : <path d="M4 24h40M12 16l-8 8 8 8M36 16l8 8-8 8" />}</g></svg>
  );
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1090, display: "flex", justifyContent: "center", gap: 18, transform: `scale(${0.7 + 0.3 * p})`, opacity: Math.min(1, p * 1.5) }}>
      <div style={box}>{ar(true)}<span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 38, color: "#fff" }}>TINGGI</span></div>
      <div style={box}>{ar(false)}<span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 38, color: "#fff" }}>LEBAR</span></div>
    </div>
  );
};

const WaPill: React.FC<{ t: number }> = ({ t }) => {
  const p = pop(t, 0, 0.4);
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1120, display: "flex", justifyContent: "center", transform: `scale(${(0.7 + 0.3 * p) * (1 + 0.02 * Math.sin(t * 5))})`, opacity: Math.min(1, p * 1.5) }}>
      <div style={{ background: C.wa, borderRadius: 999, padding: "18px 40px", border: "5px solid #fff", display: "flex", alignItems: "center", gap: 16, boxShadow: "0 14px 32px rgba(0,0,0,0.45)" }}>
        <svg width={52} height={52} viewBox="0 0 24 24" aria-hidden="true"><path fill="#fff" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.6-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.8s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.3.5-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.2z" /></svg>
        <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 50, color: "#fff" }}>013-341 6415</span>
      </div>
    </div>
  );
};

const Intro: React.FC<{ lines: string[] }> = ({ lines }) => {
  const t = useCurrentFrame() / FPS;
  const out = interpolate(t, [2.6, 3.0], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(8,38,30,0.92) 0%, rgba(8,38,30,0.75) 34%, rgba(8,38,30,0) 58%)" }} />
      <div style={{ position: "absolute", left: 60, right: 60, top: 150, display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
        <Img src={staticFile("img/logo.png")} style={{ width: 150, height: 150, borderRadius: 75, border: `4px solid ${C.gold}`, transform: `scale(${pop(t, 0, 0.4)})`, marginBottom: 14 }} />
        {lines.map((l, i) => {
          const p = pop(t, 0.2 + i * 0.18, 0.35);
          return <div key={i} style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 76, lineHeight: 1.05, textAlign: "center", transform: `translateY(${(1 - p) * 40}px)`, opacity: Math.min(1, p * 1.5), ...(i === lines.length - 1 ? goldText : { color: "#fff" }) }}>{l}</div>;
        })}
      </div>
    </AbsoluteFill>
  );
};

const EndCard: React.FC = () => {
  const t = useCurrentFrame() / FPS;
  const a = pop(t, 0, 0.45);
  const out = interpolate(t, [data.endCard - 0.3, data.endCard], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ opacity: out, background: `radial-gradient(ellipse at 50% 40%, #17533F 0%, ${C.emerald} 45%, ${C.deep} 100%)`, alignItems: "center" }}>
      <Img src={staticFile("img/logo.png")} style={{ marginTop: 300, width: 420, height: 420, borderRadius: 210, border: `6px solid ${C.gold}`, transform: `scale(${0.7 + 0.3 * a})` }} />
      <div style={{ marginTop: 70, opacity: pop(t, 0.3, 0.3), background: goldGrad, borderRadius: 999, padding: "20px 40px", border: "5px solid #fff", transform: `scale(${pop(t, 0.3, 0.35)})` }}>
        <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 48, color: C.ink, whiteSpace: "nowrap" }}>JOM, AIMI CURTAIN BANTU ANDA!</span>
      </div>
      <div style={{ marginTop: 50, display: "flex", flexDirection: "column", alignItems: "center", gap: 12, opacity: pop(t, 0.6, 0.3) }}>
        <span style={{ fontFamily: F.kin, fontWeight: 900, fontSize: 56, color: "#fff" }}>WhatsApp 013-341 6415</span>
        <span style={{ fontFamily: F.kin, fontWeight: 700, fontSize: 34, color: C.goldLight }}>Kelang Lama Square, Kulim</span>
      </div>
    </AbsoluteFill>
  );
};

const Overlays: React.FC<{ e: Edit }> = ({ e }) => {
  const t = useCurrentFrame() / FPS;
  const cap = e.caps.find((c) => t >= c.s && t < c.e);
  const ovs = (e.ovs as Ov[]).filter((o) => t >= o.s && t < o.e + 0.15);
  const ctaAt = e.cta ? e.caps[e.caps.length - 2].s : Infinity;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0) 18%, rgba(0,0,0,0) 48%, rgba(0,0,0,0.55) 70%, rgba(0,0,0,0.75) 100%)" }} />
      {ovs.map((o, i) => {
        const lt = t - o.s;
        const fade = interpolate(t, [o.e, o.e + 0.15], [1, 0], clamp);
        const shifted = { ...o, at: o.at?.map((x) => x - o.s), p: o.p?.map((x) => x - o.s) };
        return (
          <div key={i} style={{ position: "absolute", inset: 0, opacity: fade }}>
            {o.k === "chapter" && <Chapter o={o} t={lt} />}
            {o.k === "mult" && <Mult o={shifted} t={lt} />}
            {o.k === "price" && <Price o={shifted} t={lt} />}
            {o.k === "size" && <Size t={lt} />}
          </div>
        );
      })}
      {t >= ctaAt && <WaPill t={t - ctaAt} />}
      {cap && <Caption key={cap.s} text={cap.t} t={t - cap.s} len={cap.e - cap.s} />}
    </AbsoluteFill>
  );
};

export const Main: React.FC<{ name: string }> = ({ name }) => {
  useFonts();
  const e = (data.edits as Record<string, Edit>)[name];
  const END = Math.round(e.dur * FPS);
  const total = END + Math.round(data.endCard * FPS);
  return (
    <AbsoluteFill style={{ backgroundColor: C.deep }}>
      {e.segs.map((g, i) => (
        <Sequence key={i} from={Math.round(g.s * FPS)} durationInFrames={Math.round((g.e - g.s) * FPS)}>
          <Footage from={g.in} len={g.e - g.s} />
          <Audio src={staticFile("voice.wav")} startFrom={Math.round(g.in * FPS)} />
        </Sequence>
      ))}
      <Sequence durationInFrames={END}>
        <Overlays e={e} />
        <Intro lines={e.title} />
      </Sequence>
      <Sequence from={END}><EndCard /></Sequence>
      <Audio src={staticFile("music.wav")} volume={(f) => {
        const intro = interpolate(f, [0, 0.4 * FPS, 2.8 * FPS], [0.32, 0.32, 0.1], clamp);
        const end = interpolate(f, [END - 6, END + 6], [0, 0.3], clamp);
        const fadeOut = interpolate(f, [total - 15, total - 1], [1, 0], clamp);
        return Math.max(intro, 0.1, end) * fadeOut;
      }} />
    </AbsoluteFill>
  );
};
