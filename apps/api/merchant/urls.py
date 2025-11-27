from django.urls import path

from . import views

urlpatterns = [
    # Balance
    path("balance/project/", views.BalanceProjectListView.as_view(), name="balance-project-list"),
    path("balance/<str:project>/", views.BalanceRetrieveView.as_view(), name="balance-detail"),
    # Currency
    path("currency/", views.CurrencyListView.as_view(), name="currency-list"),
    # Order
    path("order/", views.OrderCreateView.as_view(), name="order-create"),
    path(
        "order/<str:merchant_external_id>/external/",
        views.OrderRetrieveExternalView.as_view(),
        name="order-detail-external",
    ),
    path("order/<uuid:pk>/internal/", views.OrderRetrieveInternalView.as_view(), name="order-detail-internal"),
    # Payout
    path("payout/", views.PayoutCreateListView.as_view(), name="payout-create-list"),
    path("payout/<uuid:pk>/", views.PayoutRetrieveView.as_view(), name="payout-retrieve"),
    # Service
    path("service/order/", views.ServiceOrderListView.as_view(), name="service-order-list"),
    path("service/payout/", views.ServicePayoutListView.as_view(), name="service-payout-list"),
]
