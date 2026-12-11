import assert from "node:assert/strict"
import { readFile } from "node:fs/promises"
import { test } from "node:test"
import {
  alarmState, createThingsBoard, formatClock, mergeLiveAttributes, mergeLiveHistory, RPC_METHODS, SAMPLE_LIMIT,
  THRESHOLDS, THRESHOLD_KEYS, validateThresholds,
} from "../src/lib/thingsboard.ts"

test("history requests raw points and keeps at most 100 recent samples per key", async (context) => {
  const points = Array.from({ length: 105 }, (_, index) => ({ ts: 105 - index, value: "29.4" }))
  const fetch = context.mock.method(globalThis, "fetch", async () => Response.json({ temp: points }))
  const api = createThingsBoard(() => "test-jwt")
  const result = await api.history("room", 60_000, new AbortController().signal, 120_000)
  const [path, options] = fetch.mock.calls[0].arguments
  const url = new URL(path, "https://thingsboard.test")
  assert.equal(url.pathname, "/api/plugins/telemetry/DEVICE/room/values/timeseries")
  assert.equal(url.searchParams.get("keys"), "temp,hum,light_pct,motion")
  assert.equal(url.searchParams.get("orderBy"), "DESC")
  assert.equal(url.searchParams.get("agg"), "NONE")
  assert.equal(url.searchParams.get("limit"), "100")
  assert.equal(url.searchParams.get("startTs"), "60000")
  assert.equal(url.searchParams.get("endTs"), "120000")
  assert.equal(options.headers.get("X-Authorization"), "Bearer test-jwt")
  assert.equal(result.temp.length, SAMPLE_LIMIT)
  assert.deepEqual(result.temp[0], { ts: 6, value: 29.4 })
  assert.deepEqual(result.hum, [])
  assert.equal(formatClock(Date.parse("2026-04-05T00:05:00Z")), "07:05")
})

test("WebSocket history deduplicates timestamps, accepts delayed samples and keeps the newest 100", () => {
  const baseline = mergeLiveHistory(undefined, {
    temp: Array.from({ length: 105 }, (_, i) => [i + 100, String(i)]),
    hum: [[90, "80"], [200, ""], [201, "63"]],
  }, 105, 205)
  const updated = mergeLiveHistory(baseline, {
    temp: [[208, "30.5"], [194, "29.4"], [94, "45"], [203, "invalid"]],
    motion: [[208, "0"]],
  }, 105, 208)
  assert.equal(updated.temp.length, 100)
  assert.deepEqual(updated.temp[0], { ts: 106, value: 6 })
  assert.deepEqual(updated.temp.find(({ ts }) => ts === 194), { ts: 194, value: 29.4 })
  assert.deepEqual(updated.temp.at(-1), { ts: 208, value: 30.5 })
  assert.deepEqual(updated.hum, [{ ts: 201, value: 63 }])
  assert.deepEqual(updated.motion, [{ ts: 208, value: 0 }])
})

test("WebSocket attributes preserve Boolean strings and ignore older updates", () => {
  const updated = mergeLiveAttributes({
    light_on: { value: "true", lastUpdateTs: 120 },
  }, { light_on: [[100, "false"], [140, "false"], [130, "true"]], fan_on: [[0, ""]] })
  assert.deepEqual(updated, { light_on: { value: "false", lastUpdateTs: 140 } })
})

test("control separates RPC, device states and inactivity attributes", async (context) => {
  const fetch = context.mock.method(globalThis, "fetch", async (path) =>
    path.includes("/rpc/") ? Response.json({ ok: true }) : Response.json([]),
  )
  const api = createThingsBoard(() => "test-jwt")
  for (const [key, method] of Object.entries(RPC_METHODS)) {
    await api.rpc("room", key, true)
    const [path, options] = fetch.mock.calls.at(-1).arguments
    assert.equal(path, "/api/rpc/twoway/room")
    assert.deepEqual(JSON.parse(options.body), { method, params: true, timeout: 5_000 })
  }
  await api.client("room")
  assert.match(fetch.mock.calls.at(-1).arguments[0], /\/values\/attributes\/CLIENT_SCOPE\?keys=/)
  await api.connection("room", new AbortController().signal)
  assert.match(fetch.mock.calls.at(-1).arguments[0], /\/values\/attributes\/SERVER_SCOPE\?keys=active%2ClastActivityTime$/)
  fetch.mock.mockImplementation(async () => Response.json({ ok: false }))
  await assert.rejects(api.rpc("room", "light_on", false), /chưa xác nhận/)
})

test("threshold validation preserves integer and decimal types and rejects inverted hysteresis", async (context) => {
  const draft = Object.fromEntries(THRESHOLD_KEYS.map((key) => [key, String(THRESHOLDS[key].defaultValue)]))
  assert.deepEqual(validateThresholds({ ...draft, temp_fan_on: "32.5" }).values, {
    temp_fan_on: 32.5, temp_fan_off: 30, temp_alarm: 38, light_th: 40, timeout_s: 60,
  })
  assert.equal(validateThresholds({ ...draft, temp_fan_off: "32" }).values, null)
  assert.equal(validateThresholds({ ...draft, light_th: "99.9" }).values, null)
  assert.equal(validateThresholds({ ...draft, light_th: "101" }).values, null)
  assert.equal(validateThresholds({ ...draft, temp_fan_on: "19" }).values, null)
  assert.equal(validateThresholds({ ...draft, temp_alarm: "81" }).values, null)
  assert.equal(validateThresholds({ ...draft, timeout_s: "4" }).values, null)
  assert.equal(validateThresholds({ ...draft, timeout_s: "3601" }).values, null)
  assert.equal(validateThresholds({ ...draft, temp_alarm: "" }).values, null)
  const fetch = context.mock.method(globalThis, "fetch", async () => new Response(null, { status: 204 }))
  await createThingsBoard(() => "test-jwt").saveThresholds("room", { light_th: 41 })
  const [path, options] = fetch.mock.calls[0].arguments
  assert.equal(path, "/api/plugins/telemetry/DEVICE/room/SHARED_SCOPE")
  assert.deepEqual(JSON.parse(options.body), { light_th: 41 })
})

test("alarm operations use platform endpoints and propagate permission failures", async (context) => {
  const fetch = context.mock.method(globalThis, "fetch", async () => new Response(null, { status: 403 }))
  const api = createThingsBoard(() => "test-jwt")
  await assert.rejects(api.changeAlarm("alarm", "ack"), /không có quyền/)
  await assert.rejects(api.changeAlarm("alarm", "clear"), /không có quyền/)
  assert.deepEqual(fetch.mock.calls.map(({ arguments: [path] }) => path), ["/api/alarm/alarm/ack", "/api/alarm/alarm/clear"])
  assert.deepEqual(alarmState({ status: "ACTIVE_UNACK" }), { acknowledged: false, cleared: false })
  assert.deepEqual(alarmState({ status: "CLEARED_ACK" }), { acknowledged: true, cleared: true })
})

test("generated JSON links the system widget to the root dashboard state", async () => {
  const content = await readFile(new URL("../dashboards/smartroom_main_dashboard.json", import.meta.url), "utf8")
  const { configuration } = JSON.parse(content)
  const [widget] = Object.values(configuration.widgets)
  assert.equal(widget.typeFullFqn, "system.cards.html_card")
  assert.match(widget.config.settings.cardHtml, /srcdoc="&lt;!doctype html&gt;/)
  assert.match(widget.config.settings.cardHtml, /SmartRoom_Node01/)
  assert.match(widget.config.settings.cardHtml, /\/api\/ws/)
  assert.doesNotMatch(widget.config.settings.cardHtml, /process\.env\.NODE_ENV/)
  assert.ok(configuration.states.default.layouts.main.widgets[widget.id])
  assert.equal(configuration.timewindow.aggregation.limit, SAMPLE_LIMIT)
  assert.equal(configuration.timewindow.timezone, "Asia/Ho_Chi_Minh")
})
