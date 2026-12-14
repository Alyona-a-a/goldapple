from django.http import JsonResponse
from .models import Category, Brand, Product


def product_list(request):
    products = Product.objects.all().values(
        "id",
        "title",
        "description",
        "price",
        "stock",
        "volume",
        "image_url",
        "category_id",
        "brand_id",
    )
    return JsonResponse({"products": list(products)})


def category_list(request):
    categories = Category.objects.all().values("id", "name", "slug")
    return JsonResponse({"categories": list(categories)})


def brand_list(request):
    brands = Brand.objects.all().values("id", "name", "slug", "country")
    return JsonResponse({"brands": list(brands)})
