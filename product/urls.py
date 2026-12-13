from django.urls import path
from . import views

urlpatterns = [
    # Categories
    path("categories/", views.CategoryListCreateView.as_view(), name="category-list"),
    path("categories/<int:id>/", views.CategoryDetailView.as_view(), name="category-detail"),

    # Products
    path("products/", views.ProductListCreateView.as_view(), name="product-list"),
    path("products/<int:id>/", views.ProductDetailView.as_view(), name="product-detail"),

    # Reviews
    path("reviews/", views.ReviewListCreateView.as_view(), name="review-list"),
    path("reviews/<int:id>/", views.ReviewDetailView.as_view(), name="review-detail"),
    path("products-reviews/", views.ProductsWithReviewsListView.as_view(), name="products-reviews"),

    # Promo Codes
    path("promo/check/", views.validate_promo_code, name="promo-check"),

    # Orders & Telegram
    path("orders/", views.OrderListCreateView.as_view(), name="order-list-create"),
    path("orders/track/", views.order_track_api, name="order-track"),
    path("orders/<int:id>/", views.OrderDetailView.as_view(), name="order-detail"),
    path("orders/<int:id>/status/", views.order_change_status, name="order-change-status"),
    path("telegram/config/", views.TelegramConfigView.as_view(), name="telegram-config"),
    path("telegram/test/", views.test_telegram_api, name="telegram-test"),
    path("telegram/webhook/", views.telegram_webhook, name="telegram-webhook"),
]
