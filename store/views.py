import stripe
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from . import stripe_api
from .models import Item, Order


def _abs(request, name):
    return request.build_absolute_uri(reverse(name))


def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return render(request, 'store/item.html', {
        'item': item,
        'publishable_key': stripe_api.publishable_key(item.currency),
    })


def buy_item(request, pk):
    item = get_object_or_404(Item, pk=pk)
    try:
        session = stripe_api.create_item_session(
            item,
            success_url=_abs(request, 'payment_success'),
            cancel_url=_abs(request, 'payment_cancel'),
        )
    except (stripe_api.StripeNotConfigured, stripe.error.StripeError) as exc:
        return JsonResponse({'error': str(exc)}, status=502)
    return JsonResponse({'id': session.id})


def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    return render(request, 'store/order.html', {
        'order': order,
        'publishable_key': stripe_api.publishable_key(order.currency),
    })


def buy_order(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        session = stripe_api.create_order_session(
            order,
            success_url=_abs(request, 'payment_success'),
            cancel_url=_abs(request, 'payment_cancel'),
        )
    except (stripe_api.StripeNotConfigured, ValueError, stripe.error.StripeError) as exc:
        return JsonResponse({'error': str(exc)}, status=502)
    return JsonResponse({'id': session.id})


def item_intent_page(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return render(request, 'store/payment_intent.html', {
        'item': item,
        'publishable_key': stripe_api.publishable_key(item.currency),
    })


def buy_item_intent(request, pk):
    item = get_object_or_404(Item, pk=pk)
    try:
        intent = stripe_api.create_item_payment_intent(item)
    except (stripe_api.StripeNotConfigured, stripe.error.StripeError) as exc:
        return JsonResponse({'error': str(exc)}, status=502)
    return JsonResponse({'clientSecret': intent.client_secret})


def payment_success(request):
    return render(request, 'store/result.html', {'ok': True})


def payment_cancel(request):
    return render(request, 'store/result.html', {'ok': False})
