export type Health = {
  status: string
  uptime_seconds: number
  contexts_loaded: Record<string, number>
  ready: boolean
  phase: number
}

export type Metadata = {
  team_name: string
  team_members: string[]
  model: string
  approach: string
  contact_email: string
  version: string
  submitted_at: string
}

export type TickAction = {
  conversation_id: string
  merchant_id: string
  customer_id: string | null
  send_as: 'vera' | 'merchant_on_behalf'
  trigger_id: string
  template_name: string
  template_params: unknown[]
  body: string
  cta: string
  suppression_key: string
  rationale: string
}

export type TickResponse = { actions: TickAction[] }
export type ReplyResponse = {
  action: 'send' | 'wait' | 'end'
  body?: string | null
  cta?: string | null
  wait_seconds?: number | null
  rationale: string
}

const request = async <T>(path: string, init?: RequestInit): Promise<{ data: T; latency: number }> => {
  const started = performance.now()
  const response = await fetch(path, { ...init, headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) } })
  const latency = Math.round(performance.now() - started)
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`)
  return { data: await response.json() as T, latency }
}

export const api = {
  health: () => request<Health>('/v1/healthz'),
  metadata: () => request<Metadata>('/v1/metadata'),
  context: (body: unknown) => request<Record<string, unknown>>('/v1/context', { method: 'POST', body: JSON.stringify(body) }),
  tick: (body: unknown) => request<TickResponse>('/v1/tick', { method: 'POST', body: JSON.stringify(body) }),
  reply: (body: unknown) => request<ReplyResponse>('/v1/reply', { method: 'POST', body: JSON.stringify(body) }),
}
