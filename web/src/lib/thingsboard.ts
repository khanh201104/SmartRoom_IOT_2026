import { openTelemetryStream, type SubscriptionData } from "./telemetry-stream.ts"

export const DEVICE_NAME = "SmartRoom_Node01"
export const TIME_ZONE = "Asia/Ho_Chi_Minh"
export const SAMPLE_LIMIT = 100
export const INACTIVITY_SECONDS = 20
export const TELEMETRY_KEYS = ["temp", "hum", "light_pct", "motion"] as const
export type TelemetryKey = (typeof TELEMETRY_KEYS)[number]
export type Point = { ts: number; value: number }
export type Telemetry = Record<TelemetryKey, Point[]>

export const RPC_METHODS = {
  light_on: "setLight",
  fan_on: "setFan",
  away_mode: "setAwayMode",
  auto_mode: "setAutoMode",
  buzzer_on: "silenceBuzzer",
} as const
export type ControlKey = keyof typeof RPC_METHODS
const CLIENT_KEYS = [...Object.keys(RPC_METHODS), "fw_ver", "source", "offline_buffered"]
const CONNECTION_KEYS = ["active", "lastActivityTime"]

const temperature = { min: -20, max: 100, integer: false, unit: "°C" }
export const THRESHOLDS = {
  temp_fan_on: { ...temperature, label: "Bật quạt", defaultValue: 32 },
  temp_fan_off: { ...temperature, label: "Tắt quạt", defaultValue: 30 },
  temp_alarm: { ...temperature, label: "Quá nhiệt", defaultValue: 38 },
  light_th: { min: 0, max: 100, integer: true, unit: "%", label: "Trời tối", defaultValue: 40 },
  timeout_s: {
    min: 0,
    // The ESP32 converts seconds to milliseconds in a 32-bit unsigned long.
    max: Math.floor(0xffffffff / 1000),
    integer: true,
    unit: "giây",
    label: "Tắt đèn khi vắng",
    defaultValue: 60,
  },
} as const
export type ThresholdKey = keyof typeof THRESHOLDS
export type ThresholdValues = Record<ThresholdKey, number>
export const THRESHOLD_KEYS = Object.keys(THRESHOLDS) as ThresholdKey[]

export type Attributes = Record<string, { value: unknown; lastUpdateTs: number }>
type LiveHandlers = {
  history(data: SubscriptionData, initial: boolean): void
  client(data: SubscriptionData, initial: boolean): void
  connection(data: SubscriptionData, initial: boolean): void
  ready(connected: boolean): void
}
export type Alarm = {
  id: { id: string }
  createdTime: number
  type: string
  severity: string
  status?: string
  acknowledged?: boolean
  cleared?: boolean
  ackTs?: number
  clearTs?: number
}
type Page<T> = { data: T[]; totalPages: number; totalElements: number; hasNext: boolean }

const fullTime = new Intl.DateTimeFormat("vi-VN", {
  timeZone: TIME_ZONE, dateStyle: "short", timeStyle: "medium",
})
const shortTime = new Intl.DateTimeFormat("vi-VN", {
  timeZone: TIME_ZONE, hour: "2-digit", minute: "2-digit",
})
export const formatTimestamp = (ts: number) => fullTime.format(ts)
export const formatClock = (ts: number) => shortTime.format(ts)

export function readBoolean(value: unknown) {
  if (value === true || value === "true") return true
  if (value === false || value === "false") return false
}

export function readNumber(value: unknown) {
  if (typeof value === "number" && Number.isFinite(value)) return value
  if (typeof value === "string" && value.trim() && Number.isFinite(Number(value))) {
    return Number(value)
  }
}

function readSamples(data: SubscriptionData, key: string): [number, unknown][] {
  const samples = data[key]
  if (!Array.isArray(samples)) return []
  return samples.filter((sample): sample is [number, unknown] =>
    Array.isArray(sample) && sample.length >= 2 &&
    typeof sample[0] === "number" && Number.isFinite(sample[0]) && sample[0] > 0,
  )
}

export function mergeLiveHistory(
  current: Telemetry | undefined, data: SubscriptionData, range: number, end = Date.now(),
): Telemetry {
  const history = {} as Telemetry
  for (const key of TELEMETRY_KEYS) {
    const points = new Map(current?.[key].map(({ ts, value }) => [ts, value]))
    for (const [ts, raw] of readSamples(data, key)) {
      const value = readNumber(raw)
      if (value !== undefined) points.set(ts, value)
    }
    history[key] = [...points]
      .filter(([ts]) => ts >= end - range && ts <= end)
      .sort(([a], [b]) => a - b)
      .slice(-SAMPLE_LIMIT)
      .map(([ts, value]) => ({ ts, value }))
  }
  return history
}

export function mergeLiveAttributes(current: Attributes | undefined, data: SubscriptionData): Attributes {
  const attributes = { ...current }
  for (const key of Object.keys(data)) {
    for (const [lastUpdateTs, value] of readSamples(data, key)) {
      if (lastUpdateTs >= (attributes[key]?.lastUpdateTs ?? 0)) {
        attributes[key] = { value, lastUpdateTs }
      }
    }
  }
  return attributes
}

export function validateThresholds(draft: Record<ThresholdKey, string>) {
  const errors: Partial<Record<ThresholdKey, string>> = {}
  const values = {} as ThresholdValues

  for (const key of THRESHOLD_KEYS) {
    const value = readNumber(draft[key])
    const { min, max, integer, unit } = THRESHOLDS[key]
    if (value === undefined || value < min || value > max || (integer && !Number.isInteger(value))) {
      errors[key] = `Nhập ${integer ? "số nguyên" : "số"} từ ${min} đến ${max} ${unit}.`
    } else {
      values[key] = value
    }
  }
  if (!errors.temp_fan_off && !errors.temp_fan_on && values.temp_fan_off >= values.temp_fan_on) {
    errors.temp_fan_off = "Ngưỡng tắt phải thấp hơn ngưỡng bật quạt."
  }
  return { errors, values: Object.keys(errors).length === 0 ? values : null }
}

export function alarmState(alarm: Alarm) {
  return {
    acknowledged: alarm.acknowledged ?? (Boolean(alarm.ackTs) || alarm.status?.endsWith("_ACK") === true),
    cleared: alarm.cleared ?? (Boolean(alarm.clearTs) || alarm.status?.startsWith("CLEARED") === true),
  }
}

class ThingsBoardError extends Error {
  constructor(status: number) {
    const messages: Record<number, string> = {
      401: "Thông tin đăng nhập chưa đúng hoặc phiên đã hết hạn.",
      403: "Tài khoản không có quyền thực hiện thao tác này.",
      404: "ThingsBoard không tìm thấy tài nguyên.",
      408: "Thiết bị chưa phản hồi trong thời gian chờ.",
      504: "ThingsBoard chờ thiết bị phản hồi quá lâu.",
    }
    super(messages[status] ?? `ThingsBoard trả về HTTP ${status}.`)
  }
}

export function errorMessage(error: unknown) {
  if (error instanceof DOMException && error.name === "TimeoutError") return "Yêu cầu quá thời gian chờ."
  if (error instanceof TypeError) return "Không kết nối được với ThingsBoard."
  if (error instanceof Error) return error.message
  return "Đã xảy ra lỗi khi gọi ThingsBoard."
}

export function createThingsBoard(getToken: () => string | null, onUnauthorized?: () => void) {
  async function request<T>(path: string, options: {
    method?: "GET" | "POST"
    body?: unknown
    signal?: AbortSignal
    authenticate?: boolean
  } = {}): Promise<T> {
    const { method = "GET", body, signal, authenticate = true } = options
    const headers = new Headers({ Accept: "application/json" })
    if (authenticate) {
      const token = getToken()
      if (!token) throw new ThingsBoardError(401)
      headers.set("X-Authorization", `Bearer ${token}`)
    }
    if (body !== undefined) headers.set("Content-Type", "application/json")
    const timeout = AbortSignal.timeout(10_000)
    const response = await fetch(path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: signal ? AbortSignal.any([timeout, signal]) : timeout,
      redirect: "error",
    })
    if (!response.ok) {
      if (authenticate && response.status === 401) onUnauthorized?.()
      throw new ThingsBoardError(response.status)
    }
    const content = await response.text()
    return (content ? JSON.parse(content) : undefined) as T
  }

  const telemetryUrl = (id: string) => `/api/plugins/telemetry/DEVICE/${encodeURIComponent(id)}`

  async function attributes(
    id: string, scope: "CLIENT_SCOPE" | "SHARED_SCOPE" | "SERVER_SCOPE",
    keys: readonly string[], signal?: AbortSignal,
  ): Promise<Attributes> {
    const query = new URLSearchParams({ keys: keys.join(",") })
    const result = await request<Array<{ key: string; value: unknown; lastUpdateTs: number }>>(
      `${telemetryUrl(id)}/values/attributes/${scope}?${query}`, { signal },
    )
    return Object.fromEntries(result.map(({ key, value, lastUpdateTs }) => [key, { value, lastUpdateTs }]))
  }

  return {
    login(username: string, password: string) {
      return request<{ token: string }>("/api/auth/login", {
        method: "POST", body: { username, password }, authenticate: false,
      })
    },
    async findDevice(signal: AbortSignal) {
      const name = { type: "ENTITY_FIELD", key: "name" }
      const result = await request<Page<{ entityId: { id: string; entityType: string } }>>(
        "/api/entitiesQuery/find", {
          method: "POST", signal, body: {
            entityFilter: { type: "entityType", entityType: "DEVICE" },
            pageLink: { pageSize: 1, page: 0 },
            entityFields: [name],
            keyFilters: [{
              key: name, valueType: "STRING",
              predicate: { type: "STRING", operation: "EQUAL", value: { defaultValue: DEVICE_NAME } },
            }],
          },
        },
      )
      const device = result.data[0]?.entityId
      if (device?.entityType !== "DEVICE" || !device.id) {
        throw new Error(`Không tìm thấy thiết bị ${DEVICE_NAME} trong phạm vi tài khoản.`)
      }
      return device.id
    },
    async history(id: string, range: number, signal: AbortSignal, end = Date.now()) {
      const query = new URLSearchParams({
        keys: TELEMETRY_KEYS.join(","),
        startTs: String(end - range),
        endTs: String(end),
        limit: String(SAMPLE_LIMIT),
        agg: "NONE",
        orderBy: "DESC",
      })
      const result = await request<Partial<Record<TelemetryKey, { ts: number; value: unknown }[]>>>(
        `${telemetryUrl(id)}/values/timeseries?${query}`, { signal },
      )
      const data = {} as Telemetry
      for (const key of TELEMETRY_KEYS) {
        const points = (result[key] ?? []).flatMap(({ ts, value }) => {
          const number = readNumber(value)
          return number !== undefined && Number.isFinite(ts) ? [{ ts, value: number }] : []
        }).sort((a, b) => a.ts - b.ts)
        data[key] = points.slice(-SAMPLE_LIMIT)
      }
      return data
    },
    client(id: string, signal?: AbortSignal) {
      return attributes(id, "CLIENT_SCOPE", CLIENT_KEYS, signal)
    },
    connection(id: string, signal: AbortSignal) {
      return attributes(id, "SERVER_SCOPE", CONNECTION_KEYS, signal)
    },
    watch(id: string, range: number, handlers: LiveHandlers) {
      const entity = { entityType: "DEVICE" as const, entityId: id }
      const feeds = [handlers.history, handlers.client, handlers.connection]
      return openTelemetryStream(getToken, () => [
        {
          ...entity, cmdId: 1, type: "TIMESERIES", keys: TELEMETRY_KEYS.join(","),
          startTs: Date.now() - range, timeWindow: range, interval: 1_000, limit: SAMPLE_LIMIT, agg: "NONE",
        },
        { ...entity, cmdId: 2, type: "ATTRIBUTES", scope: "CLIENT_SCOPE", keys: CLIENT_KEYS.join(",") },
        { ...entity, cmdId: 3, type: "ATTRIBUTES", scope: "SERVER_SCOPE", keys: CONNECTION_KEYS.join(",") },
      ], (cmdId, data, initial) => feeds[cmdId - 1]?.(data, initial), handlers.ready)
    },
    thresholds(id: string, signal: AbortSignal) {
      return attributes(id, "SHARED_SCOPE", THRESHOLD_KEYS, signal)
    },
    async rpc(id: string, key: ControlKey, value: boolean) {
      const reply = await request<{ ok?: boolean; err?: string }>(`/api/rpc/twoway/${encodeURIComponent(id)}`, {
        method: "POST", body: { method: RPC_METHODS[key], params: value, timeout: 5_000 },
      })
      if (reply?.ok !== true) throw new Error("ESP32 chưa xác nhận lệnh RPC.")
    },
    saveThresholds(id: string, values: Partial<ThresholdValues>) {
      return request<void>(`${telemetryUrl(id)}/SHARED_SCOPE`, { method: "POST", body: values })
    },
    alarms(id: string, page: number, signal: AbortSignal) {
      const query = new URLSearchParams({ pageSize: "10", page: String(page), sortProperty: "createdTime", sortOrder: "DESC" })
      return request<Page<Alarm>>(`/api/alarm/DEVICE/${encodeURIComponent(id)}?${query}`, { signal })
    },
    changeAlarm(id: string, operation: "ack" | "clear") {
      return request<Alarm | undefined>(`/api/alarm/${encodeURIComponent(id)}/${operation}`, { method: "POST" })
    },
  }
}

export type ThingsBoard = ReturnType<typeof createThingsBoard>
