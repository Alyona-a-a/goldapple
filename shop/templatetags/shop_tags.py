from django import template
from django.db.models import Sum

from catalog.models import CartItem

register = template.Library()


@register.simple_tag
def cart_count(user):
    if not user.is_authenticated:
        return 0
    return CartItem.objects.filter(cart__user=user).aggregate(n=Sum("quantity"))["n"] or 0

from django.contrib.staticfiles import finders
from django.templatetags.static import static


@register.simple_tag
def product_image(product):
    for ext in ("webp", "jpg", "jpeg", "png"):
        path = f"img/products/{product.pk}.{ext}"
        if finders.find(path):
            return static(path)
    return product.image_url