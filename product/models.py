from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название")
    slug = models.SlugField(max_length=100, blank=True, null=True, verbose_name="Слаг")
    icon = models.CharField(max_length=50, blank=True, default="fa-utensils", verbose_name="Иконка")
    order = models.PositiveIntegerField(default=0, verbose_name="Порядок")
    created = models.DateTimeField(default=timezone.now, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="products",
        verbose_name="Категория"
    )
    title = models.CharField(max_length=255, verbose_name="Название блюда")
    description = models.TextField(verbose_name="Описание")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена (сом)")
    weight = models.CharField(max_length=50, blank=True, default="", verbose_name="Вес / порция")
    image_url = models.URLField(max_length=600, blank=True, null=True, verbose_name="Ссылка на фото")
    image = models.ImageField(upload_to="products/", blank=True, null=True, verbose_name="Загруженное фото")
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=4.9, verbose_name="Рейтинг")
    is_combo = models.BooleanField(default=False, verbose_name="Комбо / Фирменное предложение")
    is_popular = models.BooleanField(default=False, verbose_name="Популярное блюдо")
    is_active = models.BooleanField(default=True, verbose_name="Активно в меню")
    created = models.DateTimeField(default=timezone.now, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Блюдо"
        verbose_name_plural = "Меню Чайханы"
        ordering = ["-is_popular", "-rating", "id"]

    def __str__(self):
        return self.title

    @property
    def display_image(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        return "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=600&q=80"


STARS = tuple((i, "* " * i) for i in range(1, 6))


class Review(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Блюдо"
    )
    author_name = models.CharField(max_length=100, default="Гость", verbose_name="Имя гостя")
    text = models.TextField(verbose_name="Текст отзыва")
    stars = models.IntegerField(choices=STARS, default=5, verbose_name="Оценка")
    created = models.DateTimeField(default=timezone.now, verbose_name="Дата отзыва")

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ["-created"]

    def __str__(self):
        return f"Отзыв на {self.product.title} ({self.stars} зв.)"


class PromoCode(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ("percent", "Процент от суммы"),
        ("fixed", "Фиксированная скидка (сом)"),
    ]
    code = models.CharField(max_length=50, unique=True, verbose_name="Код промокода")
    discount_type = models.CharField(
        max_length=10,
        choices=DISCOUNT_TYPE_CHOICES,
        default="percent",
        verbose_name="Тип скидки"
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Размер скидки (% или сом)"
    )
    min_order_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Минимальная сумма заказа"
    )
    max_uses = models.PositiveIntegerField(
        default=0,
        verbose_name="Макс. число использований (0 = без ограничений)"
    )
    used_count = models.PositiveIntegerField(default=0, verbose_name="Использован раз")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    valid_until = models.DateTimeField(null=True, blank=True, verbose_name="Действителен до")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Создан")

    class Meta:
        verbose_name = "Промокод"
        verbose_name_plural = "Промокоды"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} ({self.discount_value}{'%' if self.discount_type == 'percent' else ' сом'})"

    def is_valid(self, order_amount=0):
        if not self.is_active:
            return False, "Промокод неактивен"
        if self.valid_until and timezone.now() > self.valid_until:
            return False, "Срок действия промокода истёк"
        if self.max_uses > 0 and self.used_count >= self.max_uses:
            return False, "Промокод исчерпан"
        if float(order_amount) < float(self.min_order_amount):
            return False, f"Минимальная сумма заказа: {self.min_order_amount} сом"
        return True, "OK"

    def apply(self, amount):
        if self.discount_type == "percent":
            discount = round(float(amount) * float(self.discount_value) / 100, 2)
        else:
            discount = float(self.discount_value)
        discount = min(discount, float(amount))
        return discount, max(0, float(amount) - discount)


class Order(models.Model):
    STATUS_CHOICES = [
        ("new", "Новый"),
        ("confirmed", "Принят в работу"),
        ("cooking", "Готовится"),
        ("delivering", "В пути с курьером"),
        ("completed", "Выполнен"),
        ("cancelled", "Отменен"),
    ]
    DELIVERY_CHOICES = [
        ("delivery", "Доставка курьером"),
        ("pickup", "Самовывоз из чайханы"),
    ]
    PAYMENT_CHOICES = [
        ("mbank", "📱 MBANK перевод"),
        ("odengi", "🟡 О!Деньги"),
        ("megapay", "🟢 MegaPay"),
        ("cash", "💵 Наличными при получении"),
        ("card", "💳 Банковской картой курьеру"),
    ]

    customer_name = models.CharField(max_length=150, verbose_name="Имя гостя")
    customer_phone = models.CharField(max_length=30, verbose_name="Телефон")
    customer_telegram = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Telegram клиента (@username или chat_id)"
    )
    delivery_type = models.CharField(
        max_length=20,
        choices=DELIVERY_CHOICES,
        default="delivery",
        verbose_name="Тип доставки"
    )
    delivery_address = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Адрес доставки"
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default="cash",
        verbose_name="Способ оплаты"
    )
    comment = models.TextField(blank=True, default="", verbose_name="Пожелания к заказу")
    promo_code = models.CharField(max_length=50, blank=True, default="", verbose_name="Промокод")
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Скидка (сом)"
    )
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Итоговая сумма (сом)"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="new",
        verbose_name="Статус заказа"
    )
    telegram_sent = models.BooleanField(default=False, verbose_name="Отправлено в Telegram")
    telegram_error = models.TextField(blank=True, default="", verbose_name="Лог отправки в Telegram")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата и время заказа")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлен")

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы клиентов"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Заказ #{self.id} — {self.customer_name} ({self.total_price} сом)"

    @property
    def delivery_type_display(self):
        return dict(self.DELIVERY_CHOICES).get(self.delivery_type, self.delivery_type)

    @property
    def payment_method_display(self):
        return dict(self.PAYMENT_CHOICES).get(self.payment_method, self.payment_method)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="Заказ")
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="Блюдо"
    )
    product_title = models.CharField(max_length=255, verbose_name="Название блюда")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена за шт. (сом)")

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказов"

    def __str__(self):
        return f"{self.product_title} x {self.quantity}"

    @property
    def subtotal(self):
        return self.price * self.quantity


class TelegramConfig(models.Model):
    bot_token = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Токен Telegram бота",
        help_text="Например: 123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ"
    )
    chat_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="ID чата или канала получателя",
        help_text="Например: 123456789 или @my_chaykhana_orders"
    )
    is_active = models.BooleanField(default=True, verbose_name="Включить отправку в бот")
    mbank_number = models.CharField(
        max_length=50,
        blank=True,
        default="+996 (700) 555-777",
        verbose_name="Номер для MBANK"
    )
    mbank_qr = models.ImageField(
        upload_to="qr_codes/",
        blank=True,
        null=True,
        verbose_name="QR-код MBANK"
    )
    odengi_number = models.CharField(
        max_length=50,
        blank=True,
        default="+996 (700) 555-777",
        verbose_name="Номер для О!Деньги"
    )
    odengi_qr = models.ImageField(
        upload_to="qr_codes/",
        blank=True,
        null=True,
        verbose_name="QR-код О!Деньги"
    )
    megapay_number = models.CharField(
        max_length=50,
        blank=True,
        default="+996 (700) 555-777",
        verbose_name="Номер для MegaPay"
    )
    megapay_qr = models.ImageField(
        upload_to="qr_codes/",
        blank=True,
        null=True,
        verbose_name="QR-код MegaPay"
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Настройки Telegram бота"
        verbose_name_plural = "Настройки Telegram бота"

    def __str__(self):
        status = "Включен" if self.is_active else "Выключен"
        return f"Настройки Telegram бота ({status})"
