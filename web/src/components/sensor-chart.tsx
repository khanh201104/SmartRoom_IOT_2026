import { useId } from "react"
import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from "recharts"
import { ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart"
import { formatClock, formatTimestamp, type Point, type TelemetryKey } from "@/lib/thingsboard"

const displayNumber = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 })

export default function SensorChart({ points, sensor, label, color }: {
  points: Point[]
  sensor: TelemetryKey
  label: string
  color: string
}) {
  const gradientId = useId().replaceAll(":", "")
  const isMotion = sensor === "motion"
  const axisUnit = sensor === "temp" ? "°" : isMotion ? "" : "%"
  return (
    <ChartContainer className="sensor-chart" config={{ value: { label, color } }}>
      <AreaChart accessibilityLayer data={points} margin={{ top: 12, right: 16, left: 0, bottom: 4 }}>
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--color-value)" stopOpacity={0.38} />
            <stop offset="100%" stopColor="var(--color-value)" stopOpacity={0.025} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="ts" type="number" domain={["dataMin - 1", "dataMax + 1"]}
          tickFormatter={formatClock} tickLine={false} axisLine={false} minTickGap={28} />
        <YAxis width={42} tickLine={false} axisLine={false} allowDecimals={!isMotion}
          domain={isMotion ? [0, 1] : ["auto", "auto"]}
          tickFormatter={(value: number) => `${displayNumber.format(value)}${axisUnit}`} />
        <ChartTooltip
          labelFormatter={(value, payload) => {
            const ts = Number(payload?.[0]?.payload?.ts ?? value)
            return Number.isFinite(ts) ? formatTimestamp(ts) : String(value ?? "")
          }}
          content={<ChartTooltipContent />} />
        <Area dataKey="value" type={isMotion ? "stepAfter" : "linear"}
          fill={`url(#${gradientId})`} stroke="var(--color-value)" strokeWidth={2}
          dot={points.length === 1} isAnimationActive={false} />
      </AreaChart>
    </ChartContainer>
  )
}
