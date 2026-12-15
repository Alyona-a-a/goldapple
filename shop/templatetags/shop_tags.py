from django import template
from django.db.models import Sum

from catalog.models import CartItem

register = template.Library()


@register.simple_tag
def cart_count(user):
    if not user.is_authenticated:
        return 0
    return CartItem.objects.filter(cart__user=user).aggregate(n=Sum("quantity"))["n"] or 0
