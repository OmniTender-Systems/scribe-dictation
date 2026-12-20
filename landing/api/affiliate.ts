import { createClient } from '@vercel/kv';

const UTM_PARAMS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'];

function parseUTMFromUrl(url: string): Record<string, string> {
  try {
    const parsed = new URL(url);
    const utm: Record<string, string> = {};
    for (const param of UTM_PARAMS) {
      const value = parsed.searchParams.get(param);
      if (value) utm[param] = value;
    }
    return utm;
  } catch {
    return {};
  }
}

function getClientIp(headers: Headers): string {
  for (const header of ['x-forwarded-for', 'x-real-ip', 'cf-connecting-ip', 'true-client-ip']) {
    const value = headers.get(header);
    if (value) return value.split(',')[0].trim();
  }
  return 'unknown';
}

async function hashIp(ip: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(ip);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 16);
}

async function recordEvent(kv: any, eventType: string, data: Record<string, any>): Promise<void> {
  const event = {
    event_id: crypto.randomUUID().slice(0, 12),
    timestamp: new Date().toISOString(),
    event_type: eventType,
    ...data,
  };
  const key = `affiliate:events:${event.timestamp.slice(0, 10)}`;
  await kv.lpush(key, JSON.stringify(event));
  await kv.ltrim(key, 0, 9999); // Keep last 10k events per day
}

export async function handler(request: Request): Promise<Response> {
  const corsHeaders = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Content-Type': 'application/json',
  };

  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 200, headers: corsHeaders });
  }

  const url = new URL(request.url, 'https://scribe-dictation.local');
  const path = url.pathname;
  const query = Object.fromEntries(url.searchParams);
  const rawHeaders: any = request.headers;
  const headers: Headers = rawHeaders instanceof Headers ? rawHeaders : new Headers(rawHeaders || {});
  const ipHash = await hashIp(getClientIp(headers));

  let kvClient: any = null;

  function getKv(): any {
    if (kvClient) return kvClient;
    if (!process.env.KV_REST_API_URL || !process.env.KV_REST_API_TOKEN) return null;
    try {
      kvClient = createClient({
        url: process.env.KV_REST_API_URL,
        token: process.env.KV_REST_API_TOKEN,
      });
      return kvClient;
    } catch {
      return null;
    }
  }

  async function recordEventSafely(eventType: string, data: Record<string, any>): Promise<void> {
    const kv = getKv();
    if (!kv) return;
    try {
      await recordEvent(kv, eventType, data);
    } catch (error: any) {
      // KV is optional: tracking still succeeds, events are just not persisted
      // until a Vercel KV integration is connected (see issue #55).
      console.error('affiliate persistence unavailable:', error?.message || error);
    }
  }

  // Track landing page view
  if (path === '/api/affiliate/landing' || path === '/track/landing') {
    const utm = { ...parseUTMFromUrl(headers.get('referer') || ''), ...query };
    const body = request.method === 'POST' ? await request.json().catch(() => ({})) : {};
    const mergedUtm = { ...utm, ...(body.utm || {}) };

    await recordEventSafely('landing', {
      ip_hash: ipHash,
      utm: mergedUtm,
      referrer: headers.get('referer') || '',
      user_agent: headers.get('user-agent') || '',
      path: body.path || query.path || '/',
    });

    return Response.json({ tracked: true, event_id: crypto.randomUUID().slice(0, 12) }, { headers: corsHeaders });
  }

  // Track conversion
  if (path === '/api/affiliate/conversion' || path === '/track/conversion') {
    const body = await request.json().catch(() => ({}));
    const utm = { ...query, ...(body.utm || {}) };

    await recordEventSafely('conversion', {
      ip_hash: ipHash,
      utm,
      product: body.product || 'privacy-scribe-windows-basic',
      amount_usd: body.amount_usd || 29,
      payment_provider: body.payment_provider || 'gumroad',
      session_id: body.session_id || '',
      license_key: body.license_key ? body.license_key.slice(0, 8) + '...' : '',
    });

    return Response.json({ tracked: true }, { headers: corsHeaders });
  }

  // Get stats (admin only)
  if (path === '/api/affiliate/stats' || path === '/track/stats') {
    const auth = headers.get('authorization');
    const expected = process.env.AFFILIATE_STATS_TOKEN;
    if (expected && auth !== `Bearer ${expected}`) {
      return Response.json({ error: 'Unauthorized' }, { status: 401, headers: corsHeaders });
    }

    // Aggregate from KV
        try {
              const kv = getKv();
              if (!kv) {
                return Response.json({ error: 'Analytics storage is not configured' }, { status: 503, headers: corsHeaders });
              }
              const keys = await kv.keys('affiliate:events:*');
          let landings = 0, conversions = 0;
          const bySource: Record<string, number> = {};
          const convBySource: Record<string, number> = {};

          for (const key of keys.slice(-30)) { // Last 30 days
            const events = await kv.lrange(key, 0, -1);
            for (const eventStr of events) {
              try {
                const event = JSON.parse(eventStr);
                if (event.event_type === 'landing') {
                  landings++;
                  const src = event.utm?.utm_source || 'direct';
                  bySource[src] = (bySource[src] || 0) + 1;
                } else if (event.event_type === 'conversion') {
                  conversions++;
                  const src = event.utm?.utm_source || 'direct';
                  convBySource[src] = (convBySource[src] || 0) + 1;
                }
              } catch {}
            }
          }

          return Response.json({
            total_landings: landings,
            total_conversions: conversions,
            conversion_rate: Math.round((conversions / Math.max(landings, 1)) * 10000) / 100,
            by_source: bySource,
            conversions_by_source: convBySource,
          }, { headers: corsHeaders });
        } catch (error: any) {
          console.error('affiliate stats unavailable:', error?.message || error);
          return Response.json({ error: 'Analytics storage is not configured' }, { status: 503, headers: corsHeaders });
        }
      }

      return Response.json({ error: 'Not found' }, { status: 404, headers: corsHeaders });
}

export const GET = handler;
export const POST = handler;
