export type StreamStatus = 'connecting' | 'open'

export interface LiveStream {
  stop: () => void
}

const SLEEP_AFTER_MS = 60_000
const RETRY_MS = 3000

export function openLiveStream(
  url: string,
  listeners: Record<string, (data: string) => void>,
  onStatus: (status: StreamStatus) => void = () => {},
): LiveStream {
  let source: EventSource | null = null
  let retryTimer: ReturnType<typeof setTimeout> | undefined
  let sleepTimer: ReturnType<typeof setTimeout> | undefined
  let stopped = false

  function connect() {
    clearTimeout(retryTimer)
    source?.close()
    onStatus('connecting')
    const es = new EventSource(url)
    source = es
    es.addEventListener('open', () => onStatus('open'))
    es.addEventListener('error', () => {
      onStatus('connecting')
      if (es.readyState === EventSource.CLOSED && !stopped && source === es) {
        retryTimer = setTimeout(connect, RETRY_MS)
      }
    })
    for (const [name, handler] of Object.entries(listeners)) {
      es.addEventListener(name, (message) => handler((message as MessageEvent<string>).data))
    }
  }

  function close() {
    clearTimeout(retryTimer)
    source?.close()
    source = null
  }

  function onVisibility() {
    if (stopped) return
    if (document.visibilityState === 'hidden') {
      sleepTimer = setTimeout(close, SLEEP_AFTER_MS)
    }
    else {
      clearTimeout(sleepTimer)
      if (!source) connect()
    }
  }

  document.addEventListener('visibilitychange', onVisibility)
  if (document.visibilityState === 'visible') connect()
  else onVisibility()

  return {
    stop() {
      stopped = true
      document.removeEventListener('visibilitychange', onVisibility)
      clearTimeout(sleepTimer)
      close()
    },
  }
}
