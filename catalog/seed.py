from .models import Brand, Category, Product


def fill_db():
    c1 = Category.objects.create(name="Парфюмерия")
    c2 = Category.objects.create(name="Уход за лицом")

    b1 = Brand.objects.create(name="Chanel", country="Франция")
    b2 = Brand.objects.create(name="Dior", country="Франция")

    Product.objects.create(
        title="Chance Eau Tendre",
        description="Цветочно-фруктовый аромат",
        price=14500,
        stock=15,
        category=c1,
        brand=b1,
    )
    Product.objects.create(
        title="Miss Dior",
        description="Цветочный аромат",
        price=13200,
        stock=10,
        category=c1,
        brand=b2,
    )