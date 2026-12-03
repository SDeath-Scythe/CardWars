// Lane Rumble room relay: 4-digit room codes, per-player mailboxes and presence.
// Players match up here, then try a direct WebRTC link; if that can't connect, moves keep flowing through here.
import { getStore } from "@netlify/blobs";

const ROOM_TTL = 12 * 3600e3;
const ROLES = new Set(["host", "guest"]);
const json = (o, status = 200) => Response.json(o, { status, headers: { "cache-control": "no-store" } });
const okCode = c => typeof c === "string" && /^\d{4}$/.test(c);

export default async (req) => {
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  let b; try { b = await req.json(); } catch { return json({ error: "bad json" }, 400); }
  const store = getStore({ name: "lane-rumble-rooms", consistency: "strong" });
  const now = Date.now();
  const seen = async (code) => {
    const out = {};
    for (const r of ROLES) { const t = await store.get(`p/${code}/${r}`); out[r] = t ? now - Number(t) : null; }
    return out;
  };

  if (b.op === "create") {
    for (let k = 0; k < 40; k++) {
      const code = String(1000 + Math.floor(Math.random() * 9000));
      const cur = await store.get(`r/${code}`, { type: "json" });
      if (cur && now - (cur.last || cur.t) < ROOM_TTL) continue;
      if (cur) {   // stale room: clear its leftovers before reuse
        for (const pre of [`m/${code}/`, `p/${code}/`]) { const { blobs } = await store.list({ prefix: pre }); await Promise.all(blobs.map(x => store.delete(x.key))); }
      }
      await store.setJSON(`r/${code}`, { t: now });
      await store.set(`p/${code}/host`, String(now));
      return json({ code });
    }
    return json({ error: "no free codes, try again" }, 503);
  }

  if (!okCode(b.code)) return json({ error: "bad code" }, 400);
  const room = await store.get(`r/${b.code}`, { type: "json" });
  if (!room || now - (room.last || room.t) > ROOM_TTL) return json({ error: "no such room" }, 404);

  if (b.op === "join") return json({ ok: true, seen: await seen(b.code) });

  if (!ROLES.has(b.me) && !ROLES.has(b.to)) return json({ error: "bad role" }, 400);

  if (b.op === "send") {
    if (!ROLES.has(b.to) || !Array.isArray(b.msgs) || b.msgs.length > 60) return json({ error: "bad send" }, 400);
    await Promise.all(b.msgs.map((m, i) => typeof m === "string" && m.length < 200000
      ? store.set(`m/${b.code}/${b.to}/${(now * 100 + i).toString(36).padStart(11, "0")}-${Math.random().toString(36).slice(2, 7)}`, m) : null));
    if (now - (room.last || 0) > 60e3) await store.setJSON(`r/${b.code}`, { t: room.t, last: now });
    return json({ ok: true });
  }

  if (b.op === "recv") {
    if (!ROLES.has(b.me)) return json({ error: "bad role" }, 400);
    await store.set(`p/${b.code}/${b.me}`, String(now));
    const pre = `m/${b.code}/${b.me}/`, after = typeof b.after === "string" ? b.after : "";
    const { blobs } = await store.list({ prefix: pre });
    const keys = blobs.map(x => x.key).sort();
    const old = keys.filter(k => k <= after), fresh = keys.filter(k => k > after).slice(0, 50);
    const msgs = await Promise.all(fresh.map(async k => ({ k, d: await store.get(k) })));
    if (old.length) await Promise.all(old.map(k => store.delete(k)));   // already delivered
    const other = b.me === "host" ? "guest" : "host", pt = await store.get(`p/${b.code}/${other}`);
    return json({ msgs: msgs.filter(m => m.d != null), peer: pt ? now - Number(pt) : null });
  }

  return json({ error: "unknown op" }, 400);
};

export const config = { path: "/api/room" };
