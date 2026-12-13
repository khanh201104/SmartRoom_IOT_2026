import { useCallback, useEffect, useRef, useState } from "react"
import { errorMessage } from "@/lib/thingsboard"

type Resource<T> = { data?: T; error?: string; loading: boolean; updatedAt?: number }

export function useResource<T>(load: (signal: AbortSignal) => Promise<T>, period?: number) {
  const [state, setState] = useState<Resource<T>>({ loading: true })
  const active = useRef<AbortController | null>(null)
  const mounted = useRef(false)
  const liveVersion = useRef(0)

  const receive = useCallback((apply: (current: T | undefined) => T) => {
    if (!mounted.current) return
    liveVersion.current++
    setState((previous) => ({ data: apply(previous.data), loading: false, updatedAt: Date.now() }))
  }, [])

  const refresh = useCallback(async (replace = true) => {
    if (!mounted.current || (active.current && !replace)) return
    active.current?.abort()
    const controller = new AbortController()
    active.current = controller
    const version = liveVersion.current
    setState((previous) => ({ ...previous, loading: true }))
    try {
      const data = await load(controller.signal)
      if (!controller.signal.aborted) {
        // A WebSocket update may arrive while the REST snapshot is in flight.
        if (version === liveVersion.current) setState({ data, loading: false, updatedAt: Date.now() })
        return data
      }
    } catch (error) {
      if (!controller.signal.aborted && version === liveVersion.current) {
        setState((previous) => ({ ...previous, error: errorMessage(error), loading: false }))
      }
    } finally {
      if (active.current === controller) active.current = null
    }
  }, [load])

  useEffect(() => {
    mounted.current = true
    setState({ loading: true })
    void refresh()
    return () => {
      mounted.current = false
      active.current?.abort()
      active.current = null
    }
  }, [refresh])

  useEffect(() => {
    if (!period) return
    void refresh(false)
    const timer = window.setInterval(() => void refresh(false), period)
    return () => window.clearInterval(timer)
  }, [refresh, period])

  return { ...state, refresh, receive }
}

export type ResourceState<T> = ReturnType<typeof useResource<T>>
