const BASE = process.env.SMOKE_BASE || "http://localhost:3000";
const j = async (r) => ({ status: r.status, body: await r.json().catch(() => null) });
const post = (p, b, t) => fetch(BASE + p, { method: "POST", headers: { "Content-Type": "application/json", ...(t ? { Authorization: "Bearer " + t } : {}) }, body: JSON.stringify(b) }).then(j);
const get = (p, t) => fetch(BASE + p, { headers: t ? { Authorization: "Bearer " + t } : {} }).then(j);

(async () => {
  const out = [];
  const c = await post("/api/login", { username: "customer", password: "123456" });
  out.push(["customer login", c.status, c.body && c.body.role, !!c.body?.token]);
  const a = await post("/api/login", { username: "admin", password: "123456" });
  out.push(["admin login", a.status, a.body && a.body.role, !!a.body?.token]);

  const bad = await post("/api/login", { username: "customer", password: "wrongpass" });
  out.push(["wrong password", bad.status, bad.body?.error]);

  const ct = c.body.token, at = a.body.token;
  out.push(["admin orders without token", (await get("/api/admin/orders")).status]);
  out.push(["admin orders with customer token", (await get("/api/admin/orders", ct)).status]);

  out.push(["order negative count", (await post("/api/order", { items: [{ dish_id: 2, count: -5 }] }, ct)).status]);
  out.push(["order oversell 99", (await post("/api/order", { items: [{ dish_id: 2, count: 99 }] }, ct)).status]);
  out.push(["order bad dish", (await post("/api/order", { items: [{ dish_id: 9999, count: 1 }] }, ct)).status]);

  const o = await post("/api/order", { items: [{ dish_id: 2, count: 1 }], totalPrice: 0.01 }, ct);
  out.push(["order with tampered totalPrice", o.status, "serverTotal=" + o.body?.totalPrice, "orderId=" + o.body?.orderId]);
  const oid = o.body?.orderId;

  const mine = await get("/api/my/orders", ct);
  out.push(["my orders", mine.status, "count=" + mine.body?.orders?.length]);

  if (oid) {
    out.push(["accept", (await post("/api/admin/order/accept", { orderId: oid }, at)).status]);
    out.push(["complete", (await post("/api/admin/order/complete", { orderId: oid }, at)).status]);
    const again = await post("/api/admin/order/accept", { orderId: oid }, at);
    out.push(["accept again (should 409)", again.status, again.body?.error]);
  }
  const dishes = await get("/api/dishes");
  out.push(["dish2 stock after", dishes.body.find(d => d.id === 2).stock]);

  console.log(out.map(x => x.join(" | ")).join("\n"));
})().catch(e => { console.error("FAIL", e); process.exit(1); });
