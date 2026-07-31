import stripe
from django.conf import settings


class StripeNotConfigured(Exception):
    pass


def _conf(currency):
    return settings.STRIPE_KEYS.get((currency or 'usd').lower()) or settings.STRIPE_KEYS['usd']


def publishable_key(currency):
    return _conf(currency)['publishable']


def _secret(currency):
    secret = _conf(currency)['secret']
    if not secret:
        raise StripeNotConfigured(f'Stripe secret key for "{currency}" is not set')
    return secret


def _line_item(item, quantity=1, tax_rate_id=None):
    line = {
        'price_data': {
            'currency': item.currency,
            'product_data': {'name': item.name},
            'unit_amount': item.price_cents,
        },
        'quantity': quantity,
    }
    if item.description:
        line['price_data']['product_data']['description'] = item.description
    if tax_rate_id:
        line['tax_rates'] = [tax_rate_id]
    return line


def create_item_session(item, success_url, cancel_url):
    secret = _secret(item.currency)
    return stripe.checkout.Session.create(
        api_key=secret,
        mode='payment',
        line_items=[_line_item(item)],
        success_url=success_url,
        cancel_url=cancel_url,
    )


def create_order_session(order, success_url, cancel_url):
    secret = _secret(order.currency)
    tax_rate_id = _ensure_tax_rate(order.tax, secret) if order.tax else None

    params = {
        'api_key': secret,
        'mode': 'payment',
        'line_items': [
            _line_item(line.item, line.quantity, tax_rate_id) for line in order.lines.all()
        ],
        'success_url': success_url,
        'cancel_url': cancel_url,
    }
    if order.discount:
        params['discounts'] = [{'coupon': _ensure_coupon(order.discount, secret)}]
    return stripe.checkout.Session.create(**params)


def create_item_payment_intent(item):
    secret = _secret(item.currency)
    return stripe.PaymentIntent.create(
        api_key=secret,
        amount=item.price_cents,
        currency=item.currency,
        description=item.name,
        automatic_payment_methods={'enabled': True},
    )


def _ensure_coupon(discount, secret):
    if not discount.stripe_coupon_id:
        coupon = stripe.Coupon.create(
            api_key=secret,
            name=discount.name,
            percent_off=float(discount.percent_off),
            duration='once',
        )
        discount.stripe_coupon_id = coupon.id
        discount.save(update_fields=['stripe_coupon_id'])
    return discount.stripe_coupon_id


def _ensure_tax_rate(tax, secret):
    if not tax.stripe_tax_rate_id:
        rate = stripe.TaxRate.create(
            api_key=secret,
            display_name=tax.name,
            percentage=float(tax.percentage),
            inclusive=tax.inclusive,
        )
        tax.stripe_tax_rate_id = rate.id
        tax.save(update_fields=['stripe_tax_rate_id'])
    return tax.stripe_tax_rate_id
