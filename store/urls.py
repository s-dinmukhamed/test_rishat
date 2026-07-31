from django.urls import path

from . import views

urlpatterns = [
    path('item/<int:pk>', views.item_detail, name='item_detail'),
    path('buy/<int:pk>', views.buy_item, name='buy_item'),

    path('order/<int:pk>', views.order_detail, name='order_detail'),
    path('buy/order/<int:pk>', views.buy_order, name='buy_order'),

    path('item/<int:pk>/intent', views.item_intent_page, name='item_intent'),
    path('buy/<int:pk>/intent', views.buy_item_intent, name='buy_item_intent'),

    path('success', views.payment_success, name='payment_success'),
    path('cancel', views.payment_cancel, name='payment_cancel'),
]
