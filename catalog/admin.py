from django.contrib import admin
from .models import Category, Brand, Product, Favorite, Cart, CartItem, Order, OrderItem

admin.site.register(Category)
admin.site.register(Brand)
admin.site.register(Product)
admin.site.register(Favorite)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)