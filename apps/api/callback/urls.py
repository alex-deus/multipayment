from django.urls import path

from . import views

urlpatterns = [
    # Netext24
    path("netex24/order/", views.OrderCallbackNetex24lView.as_view(), name="netex24-order"),
    path("netex24/payout/", views.PayoutCallbackNetex24lView.as_view(), name="netex24-payout"),
    # Test
    path("test/out/", views.TestCallbackOutView.as_view(), name="test-out"),
    path("test/merchant/", views.TestCallbackMerchantView.as_view(), name="test-merchant"),
]
