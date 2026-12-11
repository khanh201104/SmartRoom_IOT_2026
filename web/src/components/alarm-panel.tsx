import { useCallback, useState } from "react"
import { BellRing, ChevronLeft, ChevronRight } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { NoData, Notice, type Feedback } from "@/components/feedback"
import { useResource } from "@/hooks/use-resource"
import { alarmState, errorMessage, formatTimestamp, type Alarm, type ThingsBoard } from "@/lib/thingsboard"

const alarmTypes: Record<string, string> = { Overheat: "Quá nhiệt", Intrusion: "Xâm nhập" }

export function AlarmPanel({ api, id }: { api: ThingsBoard; id: string }) {
  const [page, setPage] = useState(0)
  const [pending, setPending] = useState<{ id: string; operation: "ack" | "clear" }>()
  const [feedback, setFeedback] = useState<Feedback>()
  const load = useCallback((signal: AbortSignal) => api.alarms(id, page, signal), [api, id, page])
  const alarms = useResource(load, 5_000)
  const result = alarms.data

  async function act(alarm: Alarm, operation: "ack" | "clear") {
    setPending({ id: alarm.id.id, operation })
    setFeedback(undefined)
    try {
      await api.changeAlarm(alarm.id.id, operation)
      const updated = await alarms.refresh()
      setFeedback(updated
        ? { message: operation === "ack" ? "Đã xác nhận cảnh báo." : "Đã đóng cảnh báo." }
        : { error: true, message: "Đã gửi thao tác. Chưa tải lại được bảng cảnh báo." })
    } catch (error) {
      setFeedback({ error: true, message: errorMessage(error) })
    } finally {
      setPending(undefined)
    }
  }

  return (
    <Card id="alarms">
      <CardHeader>
        <CardTitle>Nhật ký cảnh báo</CardTitle>
        <CardAction><span className="panel-icon"><BellRing aria-hidden="true" /></span></CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {alarms.error && <Notice feedback={{ error: true, message: alarms.error }} />}
        <Notice feedback={feedback} />
        {alarms.loading && !result ? <Skeleton className="h-24 w-full" /> :
          result?.data.length ? (
            <Table className="alarm-table" role="table" aria-label="Nhật ký cảnh báo">
              <TableHeader role="rowgroup">
                <TableRow role="row">
                  <TableHead role="columnheader">Cảnh báo</TableHead>
                  <TableHead role="columnheader">Thời điểm</TableHead>
                  <TableHead role="columnheader">Mức độ</TableHead>
                  <TableHead role="columnheader">Trạng thái</TableHead>
                  <TableHead role="columnheader">Thao tác</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody role="rowgroup">
                {result.data.map((alarm) => {
                  const { acknowledged, cleared } = alarmState(alarm)
                  const activeRow = pending?.id === alarm.id.id
                  const label = alarmTypes[alarm.type] ?? alarm.type
                  return (
                    <TableRow key={alarm.id.id} role="row">
                      <TableCell className="alarm-type" role="cell">{label}</TableCell>
                      <TableCell className="alarm-time" role="cell">{formatTimestamp(alarm.createdTime)}</TableCell>
                      <TableCell className="alarm-severity" role="cell">
                        <Badge variant={alarm.severity === "CRITICAL" ? "destructive" : "outline"}
                          data-severity={alarm.severity}>{alarm.severity}</Badge>
                      </TableCell>
                      <TableCell className="alarm-state" role="cell">
                        <Badge variant={cleared ? "secondary" : "outline"}>
                          {cleared ? "Đã đóng" : acknowledged ? "Đã xác nhận" : "Chưa xác nhận"}
                        </Badge>
                      </TableCell>
                      <TableCell className="alarm-actions" role="cell">
                        <div className="flex gap-2">
                          <Button size="xs" variant="outline" aria-label={`Ack · ${label}`}
                            disabled={acknowledged || Boolean(pending) || Boolean(alarms.error)}
                            onClick={() => void act(alarm, "ack")}>
                            {activeRow && pending.operation === "ack" && <Spinner data-icon="inline-start" />}
                            Ack
                          </Button>
                          <Button size="xs" variant="outline" aria-label={`Clear · ${label}`}
                            disabled={cleared || Boolean(pending) || Boolean(alarms.error)}
                            onClick={() => void act(alarm, "clear")}>
                            {activeRow && pending.operation === "clear" && <Spinner data-icon="inline-start" />}
                            Clear
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          ) : result ? <NoData title="Chưa có cảnh báo" /> : null}
      </CardContent>
      {result && (page > 0 || result.hasNext) && (
        <CardFooter className="justify-between">
          <span>Trang {page + 1} / {Math.max(result.totalPages, 1)}</span>
          <div className="flex gap-2">
            <Button size="icon-sm" variant="outline" aria-label="Trang trước"
              disabled={!page || Boolean(pending)} onClick={() => setPage(page - 1)}><ChevronLeft /></Button>
            <Button size="icon-sm" variant="outline" aria-label="Trang sau"
              disabled={!result.hasNext || Boolean(pending)} onClick={() => setPage(page + 1)}><ChevronRight /></Button>
          </div>
        </CardFooter>
      )}
    </Card>
  )
}
