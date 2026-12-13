type Subscription = {
  cmdId: number
  type: "TIMESERIES" | "ATTRIBUTES"
  entityType: "DEVICE"
  entityId: string
  keys: string
  scope?: "CLIENT_SCOPE" | "SERVER_SCOPE"
  startTs?: number
  timeWindow?: number
  interval?: number
  limit?: number
  agg?: "NONE"
}

export type SubscriptionData = Record<string, unknown>

type Frame = {
  subscriptionId?: number
  errorCode?: number
  data?: SubscriptionData
}

export function openTelemetryStream(
  getToken: () => string | null,
  subscriptions: () => Subscription[],
  receive: (id: number, data: SubscriptionData, initial: boolean) => void,
  ready: (connected: boolean) => void,
) {
  // window.origin also works in the exported dashboard's about:srcdoc iframe.
  const url = new URL("/api/ws", window.origin)
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:"
  let disposed = false
  let socket: WebSocket | undefined
  let retryTimer: number | undefined
  let handshakeTimer: number | undefined
  let delay = 1_000

  function retry() {
    if (disposed) return
    retryTimer = window.setTimeout(connect, delay)
    delay = Math.min(delay * 2, 30_000)
  }

  function connect() {
    if (disposed) return
    const token = getToken()
    if (!token) {
      retry()
      return
    }

    let current: WebSocket
    try {
      current = new WebSocket(url)
    } catch {
      retry()
      return
    }
    socket = current
    const initialized = new Set<number>()
    const cmds = subscriptions()
    const ids = new Set(cmds.map(({ cmdId }) => cmdId))
    handshakeTimer = window.setTimeout(() => current.close(), 10_000)

    current.onopen = () => {
      current.send(JSON.stringify({ authCmd: { cmdId: 0, token }, cmds }))
    }

    current.onmessage = (event) => {
      let frame: Frame | null
      try {
        frame = JSON.parse(String(event.data))
      } catch {
        return
      }
      const id = frame?.subscriptionId
      if (disposed || typeof id !== "number" || !ids.has(id)) return
      if (frame?.errorCode) {
        current.close()
        return
      }
      if (!frame?.data || typeof frame.data !== "object" || Array.isArray(frame.data)) return
      const initial = !initialized.has(id)
      receive(id, frame.data, initial)
      initialized.add(id)
      if (initial && initialized.size === ids.size) {
        window.clearTimeout(handshakeTimer)
        delay = 1_000
        ready(true)
      }
    }

    current.onerror = () => current.close()
    current.onclose = () => {
      window.clearTimeout(handshakeTimer)
      if (disposed) return
      ready(false)
      retry()
    }
  }

  connect()
  return () => {
    disposed = true
    window.clearTimeout(retryTimer)
    window.clearTimeout(handshakeTimer)
    socket?.close()
  }
}
