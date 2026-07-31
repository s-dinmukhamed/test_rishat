from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Discount, Item, Order, OrderItem, Tax


class Command(BaseCommand):
    help = 'Create a few items, a discount, a tax and a sample order for testing.'

    def handle(self, *args, **options):
        mug, _ = Item.objects.get_or_create(
            name='Coffee mug',
            defaults={'description': 'Ceramic, 350 ml.', 'price': Decimal('12.00'), 'currency': 'usd'},
        )
        tshirt, _ = Item.objects.get_or_create(
            name='T-shirt',
            defaults={'description': 'Cotton, unisex.', 'price': Decimal('25.00'), 'currency': 'usd'},
        )
        notebook, _ = Item.objects.get_or_create(
            name='Notebook',
            defaults={'description': 'A5, dotted.', 'price': Decimal('9.50'), 'currency': 'eur'},
        )

        discount, _ = Discount.objects.get_or_create(name='Launch 10%', defaults={'percent_off': Decimal('10')})
        tax, _ = Tax.objects.get_or_create(name='VAT', defaults={'percentage': Decimal('20'), 'inclusive': False})

        order, created = Order.objects.get_or_create(
            pk=1, defaults={'discount': discount, 'tax': tax}
        )
        if created:
            OrderItem.objects.create(order=order, item=mug, quantity=2)
            OrderItem.objects.create(order=order, item=tshirt, quantity=1)

        self.stdout.write(self.style.SUCCESS(
            f'Items: {Item.objects.count()}, order #{order.pk} total {order.total} {order.currency.upper()}'
        ))
