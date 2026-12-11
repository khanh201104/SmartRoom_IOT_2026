import { useState, type FormEvent } from "react"
import { BellOff, Fan, Lightbulb, ScanLine, Shield, SlidersHorizontal, Wifi, WifiOff, Zap } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Switch } from "@/components/ui/switch"
import { Notice, type Feedback } from "@/components/feedback"
import type { ResourceState } from "@/hooks/use-resource"
import {
  errorMessage, formatTimestamp, readBoolean, readNumber, THRESHOLDS,
  THRESHOLD_KEYS, validateThresholds, type Attributes, type ControlKey, type ThingsBoard, type ThresholdKey,
  type ThresholdValues,
} from "@/lib/thingsboard"

const controls = [
  { key: "light_on", label: "Đèn", icon: Lightbulb },
  { key: "fan_on", label: "Quạt", icon: Fan },
  { key: "away_mode", label: "Away", icon: Shield },
  { key: "auto_mode", label: "Auto", icon: ScanLine },
] as const

export function ConnectionPanel({ connection, client }: {
  connection: ResourceState<Attributes>
  client: ResourceState<Attributes>
}) {
  const active = connection.error ? undefined : readBoolean(connection.data?.active?.value)
  const lastActivity = readNumber(connection.data?.lastActivityTime?.value)
  const firmware = client.data?.fw_ver?.value
  const buffered = readNumber(client.data?.offline_buffered?.value)
  const Icon = active === false ? WifiOff : Wifi
  return (
    <Card className="connection-card">
      <CardHeader>
        <span className="panel-icon"><Icon aria-hidden="true" /></span>
        <CardTitle>Kết nối thiết bị</CardTitle>
        <CardAction>
          <Badge variant={active === true ? "secondary" : active === false ? "destructive" : "outline"}
            data-online={active === true || undefined}>
            {active === true ? "Online" : active === false ? "Offline" : connection.loading ? "Đang kiểm tra" : "Chưa xác định"}
          </Badge>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {connection.error && <Notice feedback={{ error: true, message: connection.error }} />}
        <dl className="device-details">
          <div><dt>Hoạt động gần nhất</dt><dd>{lastActivity && lastActivity > 0 ? formatTimestamp(lastActivity) : "—"}</dd></div>
          <div><dt>Firmware</dt><dd>{typeof firmware === "string" ? firmware : "—"}</dd></div>
          <div><dt>Gói chờ gửi bù</dt><dd>{buffered ?? "—"}</dd></div>
        </dl>
      </CardContent>
    </Card>
  )
}

export function ControlsPanel({ api, id, client, online }: {
  api: ThingsBoard
  id: string
  client: ResourceState<Attributes>
  online: boolean
}) {
  const [pending, setPending] = useState<ControlKey>()
  const [feedback, setFeedback] = useState<Feedback>()

  async function command(key: ControlKey, desired: boolean, label: string) {
    setPending(key)
    setFeedback(undefined)
    try {
      await api.rpc(id, key, desired)
      const deadline = Date.now() + 3_000
      do {
        const attributes = await client.refresh()
        if (readBoolean(attributes?.[key]?.value) === desired) {
          setFeedback({ message: `${label} · Đã ${desired ? "bật" : "tắt"}.` })
          return
        }
        if (Date.now() >= deadline) break
        await new Promise((resolve) => window.setTimeout(resolve, 250))
      } while (Date.now() < deadline)
      throw new Error("Thiết bị chưa xác nhận trạng thái mới.")
    } catch (error) {
      setFeedback({ error: true, message: `${label} · ${errorMessage(error)}` })
    } finally {
      setPending(undefined)
    }
  }

  const disabled = !online || Boolean(client.error) || Boolean(pending)
  const buzzer = readBoolean(client.data?.buzzer_on?.value)
  return (
    <Card id="controls" className="controls-card">
      <CardHeader>
        <CardTitle>Điều khiển thiết bị</CardTitle>
        <CardAction><span className="panel-icon"><Zap aria-hidden="true" /></span></CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {client.error && <Notice feedback={{ error: true, message: `Lỗi đọc trạng thái. ${client.error}` }} />}
        {!online && <p className="text-muted-foreground">Cần kết nối thiết bị để gửi lệnh.</p>}
        <div className="control-grid">
          {controls.map(({ key, label, icon: Icon }) => {
            const state = readBoolean(client.data?.[key]?.value)
            return (
              <div key={key} className="control-row" data-active={state === true || undefined}>
                <span className="control-icon"><Icon aria-hidden="true" /></span>
                <div className="control-label">
                  <label htmlFor={key}>{label}</label>
                  <span id={`${key}-state`}>
                    {pending === key ? "Chờ xác nhận" : state === undefined ? "Chưa có trạng thái" : state ? "Đang bật" : "Đang tắt"}
                  </span>
                </div>
                <Switch id={key} checked={state === true} aria-describedby={`${key}-state`}
                  disabled={disabled || state === undefined}
                  onCheckedChange={(value) => void command(key, value, label)} />
              </div>
            )
          })}
        </div>
        <Button variant="outline" disabled={disabled || buzzer !== true}
          onClick={() => void command("buzzer_on", false, "Còi báo")}>
          {pending === "buzzer_on" ? <Spinner data-icon="inline-start" /> : <BellOff data-icon="inline-start" />}
          Tắt còi
        </Button>
        <Notice feedback={feedback} />
      </CardContent>
    </Card>
  )
}

export function ThresholdPanel({ api, id, thresholds }: {
  api: ThingsBoard
  id: string
  thresholds: ResourceState<Attributes>
}) {
  const [draft, setDraft] = useState<Partial<Record<ThresholdKey, string>>>({})
  const [errors, setErrors] = useState<Partial<Record<ThresholdKey, string>>>({})
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState<Feedback>()
  const values = {} as Record<ThresholdKey, string>
  for (const key of THRESHOLD_KEYS) {
    const current = readNumber(thresholds.data?.[key]?.value)
    values[key] = draft[key] ?? current?.toString() ?? ""
  }
  const hasMissing = Boolean(thresholds.data) && THRESHOLD_KEYS.some((key) => readNumber(thresholds.data?.[key]?.value) === undefined)
  const blocked = !thresholds.data || Boolean(thresholds.error) || saving

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFeedback(undefined)
    const result = validateThresholds(values)
    setErrors(result.errors)
    const validated = result.values
    if (!validated) return
    const edits: Partial<ThresholdValues> = {}
    for (const key of THRESHOLD_KEYS) {
      if (key in draft) edits[key] = validated[key]
    }
    setSaving(true)
    try {
      await api.saveThresholds(id, edits)
      const updated = await thresholds.refresh()
      if (!updated || !Object.entries(edits).every(([key, value]) => readNumber(updated[key]?.value) === value)) {
        setFeedback({ error: true, message: "Chưa xác nhận được giá trị vừa lưu." })
        return
      }
      setDraft({})
      setFeedback({ message: "Đã lưu ngưỡng." })
    } catch (error) {
      setFeedback({ error: true, message: errorMessage(error) })
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card id="thresholds">
      <CardHeader>
        <CardTitle>Ngưỡng tự động</CardTitle>
        <CardAction><span className="panel-icon"><SlidersHorizontal aria-hidden="true" /></span></CardAction>
      </CardHeader>
      <CardContent>
        <form className="flex flex-col gap-4" onSubmit={(event) => void save(event)} noValidate>
          {thresholds.error && <Notice feedback={{ error: true, message: thresholds.error }} />}
          {hasMissing && <FieldDescription>Các ô trống chưa được đặt ngưỡng. Số mờ là giá trị mặc định.</FieldDescription>}
          {thresholds.loading && !thresholds.data ? <Skeleton className="h-40 w-full" /> : (
            <FieldGroup className="threshold-grid">
              {THRESHOLD_KEYS.map((key) => {
                const { label, defaultValue, unit, integer, min, max } = THRESHOLDS[key]
                return (
                  <Field key={key} data-invalid={Boolean(errors[key]) || undefined} data-disabled={blocked || undefined}>
                    <FieldLabel htmlFor={key}>{label} ({unit})</FieldLabel>
                    <Input id={key} type="number" value={values[key]} placeholder={String(defaultValue)}
                      min={min} max={max} step={integer ? 1 : "any"} required disabled={blocked}
                      aria-invalid={Boolean(errors[key]) || undefined} aria-describedby={errors[key] ? `${key}-error` : undefined}
                      onChange={(event) => {
                        setDraft({ ...draft, [key]: event.target.value })
                        setErrors({})
                        setFeedback(undefined)
                      }} />
                    {errors[key] && <FieldError id={`${key}-error`}>{errors[key]}</FieldError>}
                  </Field>
                )
              })}
            </FieldGroup>
          )}
          <Notice feedback={feedback} />
          <Button className="self-start" type="submit" disabled={blocked || !Object.keys(draft).length}>
            {saving && <Spinner data-icon="inline-start" />}
            Lưu ngưỡng
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
