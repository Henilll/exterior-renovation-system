import { Readable } from 'node:stream'
import { pipeline } from 'node:stream/promises'

export const config = { api: { bodyParser: false } }

export default async function proxy(req, res) {
  const backend = process.env.BACKEND_URL
  if (!backend) return res.status(503).json({ detail: 'Backend URL is not configured' })
  const incoming = new URL(req.url, 'https://frontend.invalid')
  const parts = Array.isArray(req.query.path) ? req.query.path : String(req.query.path || '').split('/').filter(Boolean)
  const target = new URL('/api/' + parts.map(encodeURIComponent).join('/'), backend)
  for (const [key, value] of incoming.searchParams) {
    if (key !== 'path') target.searchParams.append(key, value)
  }
  const headers = { ...req.headers }
  for (const key of ['host', 'connection', 'transfer-encoding', 'x-forwarded-host']) delete headers[key]
  try {
    const hasBody = !['GET', 'HEAD'].includes(req.method)
    const upstream = await fetch(target, {
      method: req.method,
      headers,
      ...(hasBody ? { body: req, duplex: 'half' } : {}),
      redirect: 'manual'
    })
    res.status(upstream.status)
    upstream.headers.forEach((value, key) => {
      if (!['set-cookie', 'content-encoding', 'content-length', 'transfer-encoding', 'connection'].includes(key)) res.setHeader(key, value)
    })
    const cookies = upstream.headers.getSetCookie()
    if (cookies.length) res.setHeader('Set-Cookie', cookies)
    if (!upstream.body) return res.end()
    await pipeline(Readable.fromWeb(upstream.body), res)
  } catch {
    if (!res.headersSent) res.status(502).json({ detail: 'Backend unavailable' })
    else res.end()
  }
}
