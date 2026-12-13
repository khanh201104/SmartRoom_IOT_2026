import { CircleAlert, CircleCheck, Inbox } from "lucide-react"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"

export type Feedback = { message: string; error?: boolean }

export function Notice({ feedback }: { feedback?: Feedback }) {
  if (!feedback) return null
  return (
    <Alert role={feedback.error ? "alert" : "status"} variant={feedback.error ? "destructive" : "default"}>
      {feedback.error ? <CircleAlert /> : <CircleCheck />}
      <AlertDescription>{feedback.message}</AlertDescription>
    </Alert>
  )
}

export function NoData({ title, description }: { title: string; description?: string }) {
  return (
    <Empty>
      <EmptyHeader>
        <EmptyMedia variant="icon"><Inbox /></EmptyMedia>
        <EmptyTitle>{title}</EmptyTitle>
        {description && <EmptyDescription>{description}</EmptyDescription>}
      </EmptyHeader>
    </Empty>
  )
}
