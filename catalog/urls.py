from django.urls import path
from . import views

urlpatterns = [
    path('products/', views.product_list, name='product-list'),
    path('products/create/', views.product_create, name='product-create'),
    path('products/<int:pk>/', views.product_detail, name='product-detail'),
    path('categories/', views.category_list, name='category-list'),
    path('brands/', views.brand_list, name='brand-list'),

    path('favorites/', views.favorite_list, name='favorite-list'),
    path('favorites/add/<int:product_id>/', views.favorite_add, name='favorite-add'),
    path('favorites/remove/<int:product_id>/', views.favorite_remove, name='favorite-remove'),
    
    path('cart/', views.cart_view, name='cart-view'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart-add'),
    path('cart/remove/<int:item_id>/', views.cart_remove, name='cart-remove'),
]