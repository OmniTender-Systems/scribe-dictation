import Stripe from 'stripe';

const PRODUCTS = {
  'privacy-scribe-windows-basic': {
    name: 'Privacy Scribe — Windows Basic Lifetime',
    description: '100% offline AI voice dictation for Windows. One-time purchase, lifetime license.',
    price_usd: 2900,
    metadata: {
      product_id: 'privacy-scribe-windows-basic',
      license_type: 'lifetime',
      platform: 'windows',
      tier: 'basic',
    },
  },
};

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
  'Content-Type': 'application/json',
};

export async function handler(request: Request): Promise<Response> {
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 200, headers: corsHeaders });
  }

  if (request.method !== 'POST') {
    return Response.json({ error: 'Method not allowed' }, { status: 405, headers: corsHeaders });
  }

  try {
      const apiKey = process.env.STRIPE_SECRET_KEY;
      if (!apiKey) {
        return Response.json({ error: 'Checkout is not configured' }, { status: 503, headers: corsHeaders });
      }
      const stripe = new Stripe(apiKey, { apiVersion: '2024-06-20' });
      const body = await request.json();
      const productKey = body.product || 'privacy-scribe-windows-basic';
    const successUrl = body.success_url || 'https://scribe-dictation.vercel.app/stripe-success.html';
    const cancelUrl = body.cancel_url || 'https://scribe-dictation.vercel.app/stripe-cancel.html';

    const product = PRODUCTS[productKey as keyof typeof PRODUCTS];
    if (!product) {
      return Response.json({ error: 'Invalid product' }, { status: 400, headers: corsHeaders });
    }

    const session = await stripe.checkout.sessions.create({
      payment_method_types: ['card'],
      line_items: [{
        price_data: {
          currency: 'usd',
          product_data: {
            name: product.name,
            description: product.description,
            metadata: product.metadata,
          },
          unit_amount: product.price_usd,
        },
        quantity: 1,
      }],
      mode: 'payment',
      success_url: successUrl,
      cancel_url: cancelUrl,
      metadata: product.metadata,
      customer_email: body.email,
      allow_promotion_codes: true,
      billing_address_collection: 'required',
      tax_id_collection: { enabled: true },
    });

    return Response.json({ url: session.url, session_id: session.id }, { headers: corsHeaders });
  } catch (error: any) {
    console.error('Stripe error:', error);
    if (error.type === 'StripeError') {
      return Response.json({ error: error.message }, { status: 500, headers: corsHeaders });
    }
    return Response.json({ error: 'Server error' }, { status: 500, headers: corsHeaders });
      }
    }

    export default handler;
    export const GET = handler;
    export const POST = handler;