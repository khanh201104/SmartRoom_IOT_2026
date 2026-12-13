import { lazy, Suspense, useState } from "react"
import { Activity, Droplets, Sun, Thermometer } from "lucide-react"
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { NoData, Notice } from "@/components/feedback"
import type { ResourceState } from "@/hooks/use-resource"
import {
  formatTimestamp, TELEMETRY_KEYS,
  type Telemetry, type TelemetryKey,
} from "@/lib/thingsboard"

export const RANGES = [
  { label: "15 phút", value: 15 * 60_000 },
  { label: "1 giờ", value: 60 * 60_000 },
  { label: "24 giờ", value: 24 * 60 * 60_000 },
]

const metrics = {
  temp: { label: "Nhiệt độ", unit: "°C", color: "var(--chart-1)", icon: Thermometer },
  hum: { label: "Độ ẩm", unit: "%RH", color: "var(--chart-2)", icon: Droplets },
  light_pct: { label: "Ánh sáng", unit: "%", color: "var(--chart-3)", icon: Sun },
  motion: { label: "Chuyển động", unit: "", color: "var(--chart-4)", icon: Activity },
}

const displayNumber = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 })
const SensorChart = lazy(() => import("./sensor-chart"))
const valueText = (key: TelemetryKey, value: number) =>
  key === "motion" ? (value === 1 ? "Phát hiện" : "Không có") : displayNumber.format(value)

export function TelemetryCards({ history }: { history: ResourceState<Telemetry> }) {
  return (
    <div className="metric-grid">
      {TELEMETRY_KEYS.map((key) => {
        const { label, unit, icon: Icon } = metrics[key]
        const latest = history.data?.[key].at(-1)
        return (
          <Card key={key} data-metric={key} className="metric-card">
            <CardHeader>
              <span className="metric-icon"><Icon aria-hidden="true" /></span>
              <CardDescription>{label}</CardDescription>
            </CardHeader>
            <CardContent>
              {history.loading && !history.data ? <Skeleton className="h-8 w-24" /> : (
                <div className="metric-value">
                  {latest ? valueText(key, latest.value) : "—"}
                  {latest && unit && <span>{unit}</span>}
                </div>
              )}
              <p className="metric-time">
                {latest ? formatTimestamp(latest.ts) : history.error ? "Không tải được" : "Chưa có số đo"}
              </p>
            </CardContent>
          </Card>
        )
      })}
    </div>
  )
}

export function TelemetryPanel({ history, range, setRange }: {
  history: ResourceState<Telemetry>
  range: number
  setRange: (range: number) => void
}) {
  const [key, setKey] = useState<TelemetryKey>("temp")
  const metric = metrics[key]
  const points = history.data?.[key] ?? []
  const latest = points.at(-1)
  const MetricIcon = metric.icon
  return (
    <Card id="telemetry" className="history-card">
      <CardHeader>
        <CardTitle>Biểu đồ cảm biến</CardTitle>
        <CardAction>
          <ToggleGroup type="single" variant="outline" size="sm" aria-label="Khoảng thời gian"
            value={String(range)} onValueChange={(value) => { if (value) setRange(Number(value)) }}>
            {RANGES.map((option) => (
              <ToggleGroupItem key={option.value} value={String(option.value)}>{option.label}</ToggleGroupItem>
            ))}
          </ToggleGroup>
        </CardAction>
      </CardHeader>
      <CardContent className="history-content">
        {latest && (
          <div className="chart-reading" data-metric={key}>
            <span className="metric-icon"><MetricIcon aria-hidden="true" /></span>
            <div>
              <p>{metric.label}</p>
              <div className="metric-value">
                {valueText(key, latest.value)}
                {metric.unit && <span>{metric.unit}</span>}
              </div>
            </div>
          </div>
        )}
        <ToggleGroup className="sensor-picker" type="single" variant="outline" size="sm" aria-label="Cảm biến"
          value={key} onValueChange={(value) => { if (value) setKey(value as TelemetryKey) }}>
          {TELEMETRY_KEYS.map((sensor) => (
            <ToggleGroupItem key={sensor} value={sensor}>{metrics[sensor].label}</ToggleGroupItem>
          ))}
        </ToggleGroup>
        {history.error && <Notice feedback={{ error: true, message: `Lỗi tải số đo. ${history.error}` }} />}
        {history.loading && !history.data ? <Skeleton className="sensor-chart" /> :
          points.length === 0 ? <NoData title="Chưa có số đo" description="Thử chọn khoảng thời gian khác." /> :
            <Suspense fallback={<Skeleton className="sensor-chart" />}>
              <SensorChart points={points} sensor={key} label={metric.label} color={metric.color} />
            </Suspense>}
      </CardContent>
    </Card>
  )
}
