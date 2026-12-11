import { StrictMode, useCallback, useEffect, useMemo, useState, type FormEvent } from "react"
import { createRoot } from "react-dom/client"
import {
  Activity, BellRing, Clock3, House, LayoutDashboard, LogOut, RefreshCw, SlidersHorizontal, Zap,
} from "lucide-react"
import { AlarmPanel } from "@/components/alarm-panel"
import { ConnectionPanel, ControlsPanel, ThresholdPanel } from "@/components/device-panel"
import { Notice } from "@/components/feedback"
import { RANGES, TelemetryCards, TelemetryPanel } from "@/components/telemetry-panel"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { useResource } from "@/hooks/use-resource"
import {
  createThingsBoard, DEVICE_NAME, errorMessage, formatClock, mergeLiveAttributes, mergeLiveHistory,
  readBoolean, type ThingsBoard,
} from "@/lib/thingsboard"
import "@/index.css"

const navigation = [
  { id: "overview", label: "Tổng quan", icon: LayoutDashboard },
  { id: "telemetry", label: "Cảm biến", icon: Activity },
  { id: "controls", label: "Điều khiển", icon: Zap },
  { id: "thresholds", label: "Ngưỡng tự động", shortLabel: "Ngưỡng", icon: SlidersHorizontal },
  { id: "alarms", label: "Cảnh báo", icon: BellRing },
]

function Brand() {
  return (
    <div className="brand">
      <span className="brand-icon"><House aria-hidden="true" /></span>
      <div><strong>SmartRoom <small>Mini</small></strong></div>
    </div>
  )
}

function Dashboard({ api, id, onLogout }: { api: ThingsBoard; id: string; onLogout?: () => void }) {
  const [range, setRange] = useState(RANGES[2].value)
  const [selected, setSelected] = useState("overview")
  const [refreshing, setRefreshing] = useState(false)
  const [live, setLive] = useState(false)
  const loadHistory = useCallback((signal: AbortSignal) => api.history(id, range, signal), [api, id, range])
  const loadClient = useCallback((signal: AbortSignal) => api.client(id, signal), [api, id])
  const loadConnection = useCallback((signal: AbortSignal) => api.connection(id, signal), [api, id])
  const loadThresholds = useCallback((signal: AbortSignal) => api.thresholds(id, signal), [api, id])
  const client = useResource(loadClient, live ? undefined : 5_000)
  const connection = useResource(loadConnection, live ? undefined : 5_000)
  const online = !connection.error && readBoolean(connection.data?.active?.value) === true
  const history = useResource(loadHistory, live && online ? undefined : 5_000)
  const thresholds = useResource(loadThresholds, 15_000)
  const { receive: receiveHistory } = history
  const { receive: receiveClient } = client
  const { receive: receiveConnection } = connection

  useEffect(() => {
    setLive(false)
    return api.watch(id, range, {
      history: (data, initial) => receiveHistory((current) => mergeLiveHistory(initial ? undefined : current, data, range)),
      client: (data, initial) => receiveClient((current) => mergeLiveAttributes(initial ? undefined : current, data)),
      connection: (data, initial) => receiveConnection((current) => mergeLiveAttributes(initial ? undefined : current, data)),
      ready: setLive,
    })
  }, [api, id, range, receiveHistory, receiveClient, receiveConnection])

  async function refresh() {
    setRefreshing(true)
    await Promise.all([history.refresh(), client.refresh(), connection.refresh(), thresholds.refresh()])
    setRefreshing(false)
  }

  return (
    <div id="overview" className="dashboard-shell">
      <header className="dashboard-header">
        <Brand />
        <div className="dashboard-identity">
          <h1>Giám sát phòng</h1>
          <Badge variant="outline"><Clock3 /> UTC+7</Badge>
        </div>
        <div className="header-actions">
          <Button variant="outline" size="icon-lg" aria-label="Làm mới số đo"
            title="Làm mới số đo" onClick={() => void refresh()} disabled={refreshing}>
            {refreshing ? <Spinner /> : <RefreshCw />}
          </Button>
          {onLogout && (
            <Button variant="ghost" size="icon-lg" aria-label="Đăng xuất" title="Đăng xuất" onClick={onLogout}>
              <LogOut />
            </Button>
          )}
        </div>
      </header>
      <nav className="dashboard-nav" aria-label="Điều hướng Dashboard">
          {navigation.map(({ id: section, icon: Icon, label, shortLabel }) => (
            <Button key={section} asChild variant={selected === section ? "default" : "ghost"}>
              <a href={`#${section}`} aria-label={label} aria-current={selected === section ? "location" : undefined}
                onClick={(event) => {
                  event.preventDefault()
                  setSelected(section)
                  document.getElementById(section)?.scrollIntoView({ block: "start" })
                }}>
                <Icon data-icon="inline-start" aria-hidden="true" />
                <span>{shortLabel ?? label}</span>
              </a>
            </Button>
          ))}
      </nav>
      <main className="dashboard-main">
        <div className="dashboard-overview">
          <TelemetryPanel history={history} range={range} setRange={setRange} />
          <div className="overview-status">
            <section aria-labelledby="metrics-heading" className="metrics-section">
              <div className="section-heading">
                <h2 id="metrics-heading">Thông số môi trường</h2>
                {history.updatedAt && <span>Đồng bộ lúc {formatClock(history.updatedAt)}</span>}
              </div>
              <TelemetryCards history={history} />
            </section>
            <ConnectionPanel connection={connection} client={client} />
          </div>
        </div>
        <div className="settings-grid">
          <ControlsPanel api={api} id={id} client={client} online={online} />
          <ThresholdPanel api={api} id={id} thresholds={thresholds} />
        </div>
        <AlarmPanel api={api} id={id} />
      </main>
    </div>
  )
}

function DeviceDashboard({ api, onLogout }: { api: ThingsBoard; onLogout?: () => void }) {
  const device = useResource(api.findDevice)
  if (device.data) return <Dashboard api={api} id={device.data} onLogout={onLogout} />
  return (
    <main className="session-shell">
      <Card className="session-card">
        <CardHeader>
          <Brand />
          <CardTitle>Kết nối {DEVICE_NAME}</CardTitle>
        </CardHeader>
        <CardContent>
          {device.error
            ? <Notice feedback={{ error: true, message: device.error }} />
            : <Skeleton className="h-10 w-full" aria-label="Đang tìm thiết bị" />}
        </CardContent>
        {device.error && (
          <CardFooter className="gap-2">
            <Button disabled={device.loading} onClick={() => void device.refresh()}>Thử lại</Button>
            {onLogout && <Button variant="outline" onClick={onLogout}>Đăng xuất</Button>}
          </CardFooter>
        )}
      </Card>
    </main>
  )
}

function SignIn({ onLogin, expired }: { onLogin: (token: string) => void; expired: boolean }) {
  const [error, setError] = useState(expired ? "Phiên ThingsBoard đã hết hạn. Vui lòng đăng nhập lại." : "")
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    setError("")
    setBusy(true)
    try {
      const { token } = await createThingsBoard(() => null).login(
        String(values.get("username")).trim(), String(values.get("password")),
      )
      if (!token) throw new Error("ThingsBoard chưa trả về mã phiên đăng nhập.")
      form.reset()
      onLogin(token)
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="session-shell">
      <Card className="session-card">
        <CardHeader>
          <Brand />
          <CardTitle>Đăng nhập Dashboard</CardTitle>
          <CardDescription>Dùng tài khoản ThingsBoard có quyền truy cập {DEVICE_NAME}.</CardDescription>
        </CardHeader>
        <CardContent>
          <form id="sign-in" onSubmit={(event) => void submit(event)} className="flex flex-col gap-4">
            <FieldGroup className="gap-4">
              <Field data-disabled={busy || undefined}>
                <FieldLabel htmlFor="username">Email ThingsBoard</FieldLabel>
                <Input id="username" name="username" type="email" autoComplete="username" required disabled={busy} />
              </Field>
              <Field data-disabled={busy || undefined}>
                <FieldLabel htmlFor="password">Mật khẩu</FieldLabel>
                <Input id="password" name="password" type="password" autoComplete="current-password" required disabled={busy} />
              </Field>
            </FieldGroup>
            {error && <Notice feedback={{ error: true, message: error }} />}
          </form>
        </CardContent>
        <CardFooter>
          <Button type="submit" form="sign-in" disabled={busy} className="w-full">
            {busy && <Spinner data-icon="inline-start" />} Đăng nhập
          </Button>
        </CardFooter>
      </Card>
    </main>
  )
}

function Standalone() {
  const [token, setToken] = useState<string | null>(null)
  const [expired, setExpired] = useState(false)
  const api = useMemo(() => createThingsBoard(() => token, () => {
    setExpired(true)
    setToken(null)
  }), [token])
  return token
    ? <DeviceDashboard api={api} onLogout={() => { setExpired(false); setToken(null) }} />
    : <SignIn onLogin={setToken} expired={expired} />
}

const embedded = document.documentElement.dataset.thingsboard === "true"
const root = document.getElementById("root")
if (root) {
  createRoot(root).render(
    <StrictMode>
      {embedded
        ? <DeviceDashboard api={createThingsBoard(() => localStorage.getItem("jwt_token"))} />
        : <Standalone />}
    </StrictMode>,
  )
}
