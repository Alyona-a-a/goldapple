from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import (CreateView, DeleteView, DetailView,
                                  ListView, UpdateView)

from catalog.models import (Brand, Cart, CartItem, Category, Favorite, Order,
                            OrderItem, Product)

from .forms import LoginForm, ProductForm, RegisterForm

from django.db.models import F


class OutOfStock(Exception):
    pass


def _fav_ids(user):
    if not user.is_authenticated:
        return set()
    return set(Favorite.objects.filter(user=user).values_list("product_id", flat=True))


def _back(request, fallback="shop:product_list"):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(
        nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(nxt)
    return redirect(fallback)


class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff


# ---------- каталог ----------

class ProductListView(ListView):
    template_name = "shop/product_list.html"
    context_object_name = "products"
    paginate_by = 12

    def get_queryset(self):
        qs = Product.objects.select_related("brand", "category").order_by("-id")
        g = self.request.GET

        category = g.get("category", "")
        if category.isdigit():
            qs = qs.filter(category_id=int(category))
        brand = g.get("brand", "")
        if brand.isdigit():
            qs = qs.filter(brand_id=int(brand))

        for key, lookup in (("min_price", "price__gte"), ("max_price", "price__lte")):
            raw = g.get(key, "").replace(",", ".").strip()
            if not raw:
                continue
            try:
                value = Decimal(raw)
            except InvalidOperation:
                continue
            if value.is_finite():
                qs = qs.filter(**{lookup: value})

        q = g.get("q", "").strip().lower()
        if q:
            rows = qs.values_list("id", "title", "brand__name", "category__name")
            ids = [pid for pid, t, b, c in rows if q in f"{t} {b} {c}".lower()]
            qs = qs.filter(id__in=ids)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx.update(
            categories=Category.objects.order_by("name"),
            brands=Brand.objects.order_by("name"),
            query=params.urlencode(),
            f=self.request.GET,
            fav_ids=_fav_ids(self.request.user),
        )
        return ctx


class ProductDetailView(DetailView):
    queryset = Product.objects.select_related("brand", "category")
    template_name = "shop/product_detail.html"
    context_object_name = "product"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["is_fav"] = self.object.id in _fav_ids(self.request.user)
        return ctx


class ProductCreateView(StaffRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "shop/product_form.html"
    success_url = reverse_lazy("shop:product_list")

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Товар добавлен.")
        return super().form_valid(form)


class ProductUpdateView(StaffRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "shop/product_form.html"
    success_url = reverse_lazy("shop:product_list")

    def form_valid(self, form):
        messages.success(self.request, "Изменения сохранены.")
        return super().form_valid(form)


class ProductDeleteView(StaffRequiredMixin, DeleteView):
    model = Product
    template_name = "shop/product_confirm_delete.html"
    success_url = reverse_lazy("shop:product_list")

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, "Нельзя удалить: товар есть в заказах.")
            return redirect("shop:product_list")
        messages.success(self.request, "Товар удалён.")
        return response


# ---------- вход и регистрация ----------

class ShopLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "shop/login.html"
    redirect_authenticated_user = True


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "shop/register.html"
    success_url = reverse_lazy("shop:product_list")

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Добро пожаловать! Регистрация прошла успешно.")
        return redirect(self.success_url)


# ---------- избранное ----------

@login_required
def favorite_list(request):
    favs = Favorite.objects.filter(user=request.user).select_related(
        "product__brand", "product__category").order_by("-created_at")
    return render(request, "shop/favorites.html", {
        "favorites": favs,
        "fav_ids": {f.product_id for f in favs},
    })


@login_required
@require_POST
def favorite_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk)
    fav, created = Favorite.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, "Добавлено в избранное.")
    else:
        fav.delete()
        messages.info(request, "Удалено из избранного.")
    return _back(request)


# ---------- корзина и заказы ----------

@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    rows = [
        {"item": i, "sum": i.product.price * i.quantity}
        for i in cart.items.select_related("product__brand").order_by("id")
    ]
    total = sum((r["sum"] for r in rows), Decimal("0"))
    return render(request, "shop/cart.html", {"rows": rows, "total": total})


@login_required
@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        qty = max(1, int(request.POST.get("quantity", 1)))
    except ValueError:
        qty = 1
    if product.stock <= 0:
        messages.error(request, "Этого товара нет в наличии.")
        return _back(request)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, _ = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={"quantity": 0})
    item.quantity = min(item.quantity + qty, product.stock)
    item.save(update_fields=["quantity"])
    messages.success(request, f"«{product.title}» добавлен в корзину.")
    return _back(request)


@login_required
@require_POST
def cart_update(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    try:
        qty = int(request.POST.get("quantity", 1))
    except ValueError:
        qty = 1
    if qty <= 0:
        item.delete()
    else:
        item.quantity = min(qty, max(item.product.stock, 1))
        item.save(update_fields=["quantity"])
    return redirect("shop:cart")


@login_required
@require_POST
def cart_remove(request, item_id):
    CartItem.objects.filter(pk=item_id, cart__user=request.user).delete()
    messages.info(request, "Товар удалён из корзины.")
    return redirect("shop:cart")


@login_required
@require_POST
def checkout(request):
    cart = Cart.objects.filter(user=request.user).first()
    items = list(cart.items.select_related("product")) if cart else []
    if not items:
        messages.error(request, "Корзина пуста.")
        return redirect("shop:cart")
    try:
        with transaction.atomic():
            for i in items:
                updated = Product.objects.filter(
                    pk=i.product_id, stock__gte=i.quantity
                ).update(stock=F("stock") - i.quantity)
                if not updated:
                    raise OutOfStock(i.product.title)
            order = Order.objects.create(
                user=request.user,
                total=sum((i.product.price * i.quantity for i in items), Decimal("0")),
            )
            OrderItem.objects.bulk_create([
                OrderItem(order=order, product=i.product,
                          quantity=i.quantity, price=i.product.price)
                for i in items
            ])
            cart.items.all().delete()
    except OutOfStock as e:
        messages.error(request, f"«{e}»: товара недостаточно на складе.")
        return redirect("shop:cart")
    messages.success(request, f"Заказ №{order.id} оформлен.")
    return redirect("shop:orders")


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related(
        "items__product").order_by("-id")
    return render(request, "shop/orders.html", {"orders": orders})
