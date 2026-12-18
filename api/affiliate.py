#!/usr/bin/env python3
"""
Affiliate / Referral Tracking System for Privacy Scribe

Simple, privacy-friendly referral tracking:
- No cookies, no persistent identifiers
- Uses UTM parameters + sessionStorage for attribution
- Tracks: referrer, source, medium, campaign, content, term
- Stores conversion events in JSONL (can pipe to DB/analytics)
- Vercel serverless function compatible
"""

import os
import json
import uuid
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse
from http.server import BaseHTTPRequestHandler
import base64

# In production, use a proper database (Vercel KV, Upstash Redis, Supabase, etc.)
# For now, append to JSONL file (works for low volume, demo purposes)
EVENTS_FILE = os.environ.get('AFFILIATE_EVENTS_FILE', '/tmp/affiliate_events.jsonl')

UTM_PARAMS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term']
REFERRER_HEADER = 'referer'

def parse_utm_from_url(url: str) -> dict:
    """Extract UTM parameters from URL"""
    try:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        return {k: v[0] for k, v in query.items() if k in UTM_PARAMS}
    except Exception:
        return {}

def get_client_ip(headers: dict) -> str:
    """Extract client IP from headers (respects Vercel/Cloudflare proxies)"""
    # Vercel sets x-forwarded-for
    for header in ['x-forwarded-for', 'x-real-ip', 'cf-connecting-ip', 'true-client-ip']:
        if header in headers:
            ip = headers[header].split(',')[0].strip()
            if ip:
                return ip
    return 'unknown'

def hash_ip(ip: str) -> str:
    """Pseudo-anonymize IP for privacy (GDPR-friendly)"""
    import hashlib
    return hashlib.sha256(ip.encode()).hexdigest()[:16]

def record_event(event_type: str, data: dict):
    """Append event to JSONL file"""
    event = {
        'event_id': str(uuid.uuid4())[:12],
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'event_type': event_type,
        **data
    }
    try:
        with open(EVENTS_FILE, 'a') as f:
            f.write(json.dumps(event) + '\n')
    except Exception as e:
        print(f"Failed to write event: {e}")

def handler(request):
    """Vercel serverless function for affiliate tracking"""
    method = request.get('method', 'GET')
    path = request.get('path', '/')
    query = request.get('query', {})
    headers = {k.lower(): v for k, v in request.get('headers', {}).items()}
    body = request.get('body', '{}')

    # CORS headers
    cors_headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Content-Type': 'application/json'
    }

    if method == 'OPTIONS':
        return { 'statusCode': 200, 'headers': cors_headers, 'body': '' }

    # Track page view / landing
    if path == '/track/landing' or path == '/api/affiliate/landing':
        utm = {k: query.get(k) for k in UTM_PARAMS if query.get(k)}
        ref = headers.get(REFERRER_HEADER, '')
        utm_from_ref = parse_utm_from_url(ref) if ref else {}
        ip_hash = hash_ip(get_client_ip(headers))

        # Merge UTM from query params (higher priority) and referrer
        merged_utm = {**utm_from_ref, **utm}

        record_event('landing', {
            'ip_hash': ip_hash,
            'utm': merged_utm,
            'referrer': ref,
            'user_agent': headers.get('user-agent', ''),
            'path': query.get('path', '/')
        })

        return {
            'statusCode': 200,
            'headers': cors_headers,
            'body': json.dumps({ 'tracked': True, 'event_id': str(uuid.uuid4())[:12] })
        }

    # Track conversion (purchase completed)
    if path == '/track/conversion' or path == '/api/affiliate/conversion':
        try:
            data = json.loads(body) if isinstance(body, str) else body
        except Exception:
            data = {}

        utm = {k: query.get(k) for k in UTM_PARAMS if query.get(k)}
        # Also accept UTM from sessionStorage via body
        if 'utm' in data:
            utm = {**utm, **data['utm']}

        ip_hash = hash_ip(get_client_ip(headers))

        record_event('conversion', {
            'ip_hash': ip_hash,
            'utm': utm,
            'product': data.get('product', 'privacy-scribe-windows-basic'),
            'amount_usd': data.get('amount_usd', 29),
            'payment_provider': data.get('payment_provider', 'gumroad'),  # gumroad | stripe
            'session_id': data.get('session_id', ''),
            'license_key': data.get('license_key', '')[:8] + '...' if data.get('license_key') else ''
        })

        return {
            'statusCode': 200,
            'headers': cors_headers,
            'body': json.dumps({ 'tracked': True })
        }

    # Get stats (admin only - protect with auth in production)
    if path == '/track/stats' or path == '/api/affiliate/stats':
        # Simple auth check
        auth = headers.get('authorization', '')
        expected = os.environ.get('AFFILIATE_STATS_TOKEN', '')
        if expected and auth != f'Bearer {expected}':
            return {
                'statusCode': 401,
                'headers': cors_headers,
                'body': json.dumps({ 'error': 'Unauthorized' })
            }

        try:
            events = []
            with open(EVENTS_FILE, 'r') as f:
                for line in f:
                    if line.strip():
                        events.append(json.loads(line))
        except FileNotFoundError:
            events = []

        # Aggregate
        landings = [e for e in events if e['event_type'] == 'landing']
        conversions = [e for e in events if e['event_type'] == 'conversion']

        by_source = {}
        for e in landings:
            src = e.get('utm', {}).get('utm_source', 'direct')
            by_source[src] = by_source.get(src, 0) + 1

        conv_by_source = {}
        for e in conversions:
            src = e.get('utm', {}).get('utm_source', 'direct')
            conv_by_source[src] = conv_by_source.get(src, 0) + 1

        return {
            'statusCode': 200,
            'headers': cors_headers,
            'body': json.dumps({
                'total_landings': len(landings),
                'total_conversions': len(conversions),
                'conversion_rate': round(len(conversions) / max(len(landings), 1) * 100, 2),
                'by_source': by_source,
                'conversions_by_source': conv_by_source,
                'recent_events': events[-50:]
            })
        }

    return {
        'statusCode': 404,
        'headers': cors_headers,
        'body': json.dumps({ 'error': 'Not found' })
    }


# Client-side JS snippet to include on landing page
CLIENT_JS = """
<!-- Affiliate Tracking Client (include in <head>) -->
<script>
(function() {
  'use strict';

  // Capture UTM params on first visit, store in sessionStorage
  function captureUTM() {
    const params = new URLSearchParams(window.location.search);
    const utm = {};
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(k => {
      if (params.has(k)) utm[k] = params.get(k);
    });
    if (Object.keys(utm).length > 0) {
      sessionStorage.setItem('ps_utm', JSON.stringify(utm));
    }
    // Also capture referrer
    if (document.referrer) {
      sessionStorage.setItem('ps_referrer', document.referrer);
    }
  }

  // Track landing page view
  function trackLanding() {
    const utm = JSON.parse(sessionStorage.getItem('ps_utm') || '{}');
    const referrer = sessionStorage.getItem('ps_referrer') || '';
    fetch('/api/affiliate/landing', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ utm, referrer, path: window.location.pathname }),
      keepalive: true
    }).catch(() => {}); // Silently fail
  }

  // Track conversion (call after successful payment)
  window.trackPrivacyScribeConversion = function(data) {
    const utm = JSON.parse(sessionStorage.getItem('ps_utm') || '{}');
    fetch('/api/affiliate/conversion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...data, utm }),
      keepalive: true
    }).catch(() => {});
  };

  // Auto-track on load
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => { captureUTM(); trackLanding(); });
  } else {
    captureUTM(); trackLanding();
  }
})();
</script>
"""

if __name__ == '__main__':
    # Demo: print client JS for embedding
    print(CLIENT_JS)