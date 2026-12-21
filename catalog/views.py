from django.http import JsonResponse
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from .models import Category, Brand, Product
from django.db.models.functions import Lower
import json
from .models import Favorite, Cart, CartItem
from .models import Order, OrderItem
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import F, ProtectedError


def product_list(request):
    products = Product.objects.all().order_by("id")

    category = request.GET.get("category")
    if category:
        products = products.filter(category_id=category)

    brand = request.GET.get("brand")
    if brand:
        products = products.filter(brand_id=brand)

    min_price = request.GET.get("min_price")
    max_price = request.GET.get("max_price")
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    search = request.GET.get("search")
    if search:
        search = search.strip().lower()
        products = [p for p in products if search in p.title.lower()]

    from django.core.paginator import Paginator

    page = request.GET.get("page", 1)
    paginator = Paginator(products, 10)
    page_obj = paginator.get_page(page)

    data = [
        {
            "id": p.id,
            "title": p.title,
            "description": p.description,
            "price": str(p.price),
            "stock": p.stock,
            "volume": p.volume,
            "image_url": p.image_url,
            "category_id": p.category_id,
            "brand_id": p.brand_id,
        }
        for p in page_obj.object_list
    ]

    return JsonResponse(
        {
            "products": data,
            "page": page_obj.number,
            "total_pages": paginator.num_pages,
            "total_products": paginator.count,
        }
    )


@csrf_exempt
def product_detail(request, pk):
    try:
        product = Product.objects.get(pk=pk)
    except Product.DoesNotExist:
        return JsonResponse({"error": "Product not found"}, status=404)

    if request.method == "GET":
        data = {
            "id": product.id,
            "title": product.title,
            "description": product.description,
            "price": str(product.price),
            "stock": product.stock,
            "volume": product.volume,
            "image_url": product.image_url,
            "category_id": product.category_id,
            "brand_id": product.brand_id,
        }
        return JsonResponse(data)

    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({"error": "Permission denied"}, status=403)

    if request.method == "PUT":
        try:
            body = json.loads(request.body)
            product.title = body.get("title", product.title)
            product.description = body.get("description", product.description)
            product.price = body.get("price", product.price)
            product.stock = body.get("stock", product.stock)
            product.volume = body.get("volume", product.volume)
            product.image_url = body.get("image_url", product.image_url)
            product.category_id = body.get("category_id", product.category_id)
            product.brand_id = body.get("brand_id", product.brand_id)
            product.save()
            return JsonResponse({"message": "Product updated"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    if request.method == "DELETE":
        product.delete()
        return JsonResponse({"message": "Product deleted"})

    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def product_create(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({"error": "Permission denied"}, status=403)

    try:
        body = json.loads(request.body)
        product = Product.objects.create(
            title=body["title"],
            description=body.get("description", ""),
            price=body["price"],
            stock=body.get("stock", 0),
            volume=body.get("volume", ""),
            image_url=body.get("image_url", ""),
            category_id=body["category_id"],
            brand_id=body["brand_id"],
        )
        return JsonResponse(
            {"id": product.id, "message": "Product created"}, status=201
        )
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


def category_list(request):
    categories = Category.objects.all().values("id", "name", "slug")
    return JsonResponse({"categories": list(categories)})


def brand_list(request):
    brands = Brand.objects.all().values("id", "name", "slug", "country")
    return JsonResponse({"brands": list(brands)})


@csrf_exempt
def favorite_list(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    favorites = Favorite.objects.filter(user=request.user).select_related("product")
    data = [
        {
            "id": f.id,
            "product_id": f.product.id,
            "title": f.product.title,
            "price": str(f.product.price),
        }
        for f in favorites
    ]
    return JsonResponse({"favorites": data})


@csrf_exempt
def favorite_add(request, product_id):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    product = Product.objects.filter(id=product_id).first()
    if not product:
        return JsonResponse({"error": "Product not found"}, status=404)

    favorite, created = Favorite.objects.get_or_create(
        user=request.user, product=product
    )
    if created:
        return JsonResponse({"message": "Added to favorites"}, status=201)
    return JsonResponse({"message": "Already in favorites"}, status=200)


@csrf_exempt
def favorite_remove(request, product_id):
    if request.method != "DELETE":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    deleted, _ = Favorite.objects.filter(
        user=request.user, product_id=product_id
    ).delete()
    if deleted:
        return JsonResponse({"message": "Removed from favorites"})
    return JsonResponse({"error": "Not found"}, status=404)


@csrf_exempt
def cart_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = cart.items.select_related("product").all()

    data = [
        {
            "id": item.id,
            "product_id": item.product.id,
            "title": item.product.title,
            "price": str(item.product.price),
            "quantity": item.quantity,
            "total": str(item.product.price * item.quantity),
        }
        for item in items
    ]
    total_sum = sum(float(item.product.price) * item.quantity for item in items)
    return JsonResponse({"items": data, "total": str(total_sum)})


@csrf_exempt
def cart_add(request, product_id):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    product = Product.objects.filter(id=product_id).first()
    if not product:
        return JsonResponse({"error": "Product not found"}, status=404)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        item.quantity += 1
        item.save()

    return JsonResponse({"message": "Added to cart"}, status=201)


@csrf_exempt
def cart_remove(request, item_id):
    if request.method != "DELETE":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    deleted, _ = CartItem.objects.filter(id=item_id, cart__user=request.user).delete()
    if deleted:
        return JsonResponse({"message": "Removed from cart"})
    return JsonResponse({"error": "Not found"}, status=404)


@csrf_exempt
def profile_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    return JsonResponse(
        {
            "id": request.user.id,
            "username": request.user.username,
            "email": request.user.email,
            "is_staff": request.user.is_staff,
        }
    )


@csrf_exempt
def order_list(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    orders = Order.objects.filter(user=request.user).prefetch_related("items__product")
    data = []
    for order in orders:
        items = [
            {
                "product_id": item.product.id,
                "title": item.product.title,
                "quantity": item.quantity,
                "price": str(item.price),
            }
            for item in order.items.all()
        ]
        data.append(
            {
                "id": order.id,
                "status": order.status,
                "total": str(order.total),
                "created_at": order.created_at.isoformat(),
                "items": items,
            }
        )
    return JsonResponse({"orders": data})


@csrf_exempt
def create_order(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    cart = Cart.objects.filter(user=request.user).first()
    if not cart or not cart.items.exists():
        return JsonResponse({"error": "Cart is empty"}, status=400)

    total = sum(item.product.price * item.quantity for item in cart.items.all())
    order = Order.objects.create(user=request.user, total=total)

    for item in cart.items.all():
        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity,
            price=item.product.price,
        )

    cart.items.all().delete()

    return JsonResponse(
        {"message": "Order created", "order_id": order.id, "total": str(total)},
        status=201,
    )
