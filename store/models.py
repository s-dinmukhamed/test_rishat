from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Currency(models.TextChoices):
    USD = 'usd', 'USD'
    EUR = 'eur', 'EUR'


def to_cents(amount):
    return int((Decimal(amount) * 100).quantize(Decimal('1')))


class Item(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))]
    )
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.USD)

    def __str__(self):
        return f'{self.name} ({self.price} {self.currency.upper()})'

    @property
    def price_cents(self):
        return to_cents(self.price)


class Discount(models.Model):
    name = models.CharField(max_length=255)
    percent_off = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Percent off, 0-100.',
    )
    stripe_coupon_id = models.CharField(max_length=255, blank=True, editable=False)

    def __str__(self):
        return f'{self.name} (-{self.percent_off}%)'


class Tax(models.Model):
    name = models.CharField(max_length=255)
    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))],
    )
    inclusive = models.BooleanField(
        default=False, help_text='Whether the tax is already included in the item price.'
    )
    stripe_tax_rate_id = models.CharField(max_length=255, blank=True, editable=False)

    class Meta:
        verbose_name_plural = 'taxes'

    def __str__(self):
        return f'{self.name} ({self.percentage}%)'


class Order(models.Model):
    items = models.ManyToManyField(Item, through='OrderItem', related_name='orders')
    discount = models.ForeignKey(
        Discount, null=True, blank=True, on_delete=models.SET_NULL, related_name='orders'
    )
    tax = models.ForeignKey(
        Tax, null=True, blank=True, on_delete=models.SET_NULL, related_name='orders'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Order #{self.pk}'

    @property
    def currency(self):
        currencies = {line.item.currency for line in self.lines.all()}
        if len(currencies) > 1:
            raise ValueError('Order mixes currencies: ' + ', '.join(sorted(currencies)))
        return currencies.pop() if currencies else Currency.USD

    @property
    def subtotal(self):
        return sum((line.item.price * line.quantity for line in self.lines.all()), Decimal('0'))

    @property
    def total(self):
        total = self.subtotal
        if self.discount:
            total -= total * self.discount.percent_off / 100
        if self.tax and not self.tax.inclusive:
            total += total * self.tax.percentage / 100
        return total.quantize(Decimal('0.01'))


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='lines')
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('order', 'item')

    def __str__(self):
        return f'{self.quantity} x {self.item.name}'
