from django.urls import path
from . import views, auth_views

urlpatterns = [
    path("products/", views.product_list, name="product-list"),
    path("products/create/", views.product_create, name="product-create"),
    path("products/<int:pk>/", views.product_detail, name="product-detail"),
    path("categories/", views.category_list, name="category-list"),
    path("brands/", views.brand_list, name="brand-list"),
    path("favorites/", views.favorite_list, name="favorite-list"),
    path("favorites/add/<int:product_id>/", views.favorite_add, name="favorite-add"),
    path(
        "favorites/remove/<int:product_id>/",
        views.favorite_remove,
        name="favorite-remove",
    ),
    path("cart/", views.cart_view, name="cart-view"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart-add"),
    path("cart/remove/<int:item_id>/", views.cart_remove, name="cart-remove"),
    path("auth/register/", auth_views.register, name="register"),
    path("auth/login/", auth_views.login_view, name="login"),
    path("auth/logout/", auth_views.logout_view, name="logout"),
    path("auth/change-password/", auth_views.change_password, name="change-password"),
    path(
        "auth/password-reset/",
        auth_views.password_reset_request,
        name="password-reset-request",
    ),
    path(
        "auth/password-reset-confirm/",
        auth_views.password_reset_confirm,
        name="password-reset-confirm",
    ),
    path("profile/", views.profile_view, name="profile"),
    path("orders/", views.order_list, name="order-list"),
    path("orders/create/", views.create_order, name="order-create"),
]
