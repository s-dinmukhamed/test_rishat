from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Discount, Item, Order, OrderItem, Tax

TEST_KEYS = {
    'usd': {'secret': 'sk_test_usd', 'publishable': 'pk_test_usd'},
    'eur': {'secret': 'sk_test_eur', 'publishable': 'pk_test_eur'},
}


@override_settings(STRIPE_KEYS=TEST_KEYS)
class ItemViewTests(TestCase):
    def setUp(self):
        self.item = Item.objects.create(name='Mug', price=Decimal('12.00'), currency='usd')

    def test_item_page_renders_with_publishable_key(self):
        res = self.client.get(reverse('item_detail', args=[self.item.pk]))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Mug')
        self.assertContains(res, 'pk_test_usd')

    def test_eur_item_uses_eur_publishable_key(self):
        eur = Item.objects.create(name='Notebook', price=Decimal('9.50'), currency='eur')
        res = self.client.get(reverse('item_detail', args=[eur.pk]))
        self.assertContains(res, 'pk_test_eur')

    @mock.patch('store.views.stripe_api.create_item_session')
    def test_buy_returns_session_id(self, create_session):
        create_session.return_value = mock.Mock(id='cs_test_123')
        res = self.client.get(reverse('buy_item', args=[self.item.pk]))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {'id': 'cs_test_123'})

    @mock.patch('store.views.stripe_api.create_item_payment_intent')
    def test_payment_intent_returns_client_secret(self, create_intent):
        create_intent.return_value = mock.Mock(client_secret='pi_test_secret')
        res = self.client.get(reverse('buy_item_intent', args=[self.item.pk]))
        self.assertEqual(res.json(), {'clientSecret': 'pi_test_secret'})


@override_settings(STRIPE_KEYS=TEST_KEYS)
class OrderTests(TestCase):
    def test_total_applies_discount_then_tax(self):
        mug = Item.objects.create(name='Mug', price=Decimal('10.00'), currency='usd')
        order = Order.objects.create(
            discount=Discount.objects.create(name='10%', percent_off=Decimal('10')),
            tax=Tax.objects.create(name='VAT', percentage=Decimal('20')),
        )
        OrderItem.objects.create(order=order, item=mug, quantity=2)
        self.assertEqual(order.total, Decimal('21.60'))

    def test_mixed_currency_order_is_rejected(self):
        order = Order.objects.create()
        OrderItem.objects.create(order=order, item=Item.objects.create(name='A', price=1, currency='usd'))
        OrderItem.objects.create(order=order, item=Item.objects.create(name='B', price=1, currency='eur'))
        with self.assertRaises(ValueError):
            _ = order.currency

    @mock.patch('store.views.stripe_api.create_order_session')
    def test_buy_order_returns_session_id(self, create_session):
        create_session.return_value = mock.Mock(id='cs_order_1')
        order = Order.objects.create()
        OrderItem.objects.create(order=order, item=Item.objects.create(name='A', price=1, currency='usd'))
        res = self.client.get(reverse('buy_order', args=[order.pk]))
        self.assertEqual(res.json(), {'id': 'cs_order_1'})
