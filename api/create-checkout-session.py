import os
import json
import stripe

# Initialize Stripe with secret key from environment
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

# Product configuration
PRODUCTS = {
    'privacy-scribe-windows-basic': {
        'name': 'Privacy Scribe — Windows Basic Lifetime',
        'description': '100% offline AI voice dictation for Windows. One-time purchase, lifetime license.',
        'price_usd': 2900,  # $29.00 in cents
        'metadata': {
            'product_id': 'privacy-scribe-windows-basic',
            'license_type': 'lifetime',
            'platform': 'windows',
            'tier': 'basic'
        }
    }
}

def handler(request):
    """Vercel serverless function to create Stripe Checkout Session"""
    if request.method != 'POST':
        return {
            'statusCode': 405,
            'headers': { 'Content-Type': 'application/json' },
            'body': json.dumps({ 'error': 'Method not allowed' })
        }

    try:
        data = json.loads(request.body)
        product_key = data.get('product', 'privacy-scribe-windows-basic')
        success_url = data.get('success_url', 'https://scribe-dictation.vercel.app/stripe-success.html')
        cancel_url = data.get('cancel_url', 'https://scribe-dictation.vercel.app/stripe-cancel.html')

        if product_key not in PRODUCTS:
            return {
                'statusCode': 400,
                'headers': { 'Content-Type': 'application/json' },
                'body': json.dumps({ 'error': 'Invalid product' })
            }

        product = PRODUCTS[product_key]

        # Create Stripe Checkout Session
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': product['name'],
                        'description': product['description'],
                        'metadata': product['metadata']
                    },
                    'unit_amount': product['price_usd'],
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=success_url,
            cancel_url=cancel_url,
            metadata=product['metadata'],
            customer_email=data.get('email'),  # Optional pre-fill
            allow_promotion_codes=True,
            billing_address_collection='required',
            tax_id_collection={'enabled': True},
        )

        return {
            'statusCode': 200,
            'headers': { 'Content-Type': 'application/json' },
            'body': json.dumps({ 'url': session.url, 'session_id': session.id })
        }

    except stripe.error.StripeError as e:
        return {
            'statusCode': 500,
            'headers': { 'Content-Type': 'application/json' },
            'body': json.dumps({ 'error': f'Stripe error: {str(e)}' })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': { 'Content-Type': 'application/json' },
            'body': json.dumps({ 'error': f'Server error: {str(e)}' })
        }

# For local testing
if __name__ == '__main__':
    class MockRequest:
        method = 'POST'
        body = json.dumps({'product': 'privacy-scribe-windows-basic'})

    print(json.dumps(handler(MockRequest()), indent=2))