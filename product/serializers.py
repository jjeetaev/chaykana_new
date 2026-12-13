from rest_framework import serializers
from django.db.models import Avg
from .models import Category, Product, Review, Order, OrderItem, TelegramConfig, PromoCode


class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "icon", "order", "products_count"]

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Название категории не может быть пустым.")
        return name


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    display_image = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "title",
            "description",
            "price",
            "weight",
            "category",
            "category_name",
            "display_image",
            "image_url",
            "image",
            "rating",
            "is_combo",
            "is_popular",
            "is_active",
            "created",
        ]

    def validate_title(self, value):
        val = value.strip()
        if not val:
            raise serializers.ValidationError("Название блюда не может быть пустым.")
        return val

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Цена должна быть больше нуля.")
        return value


class ReviewSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source="product.title", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "author_name", "text", "stars", "product", "product_title", "created"]

    def validate_stars(self, value):
        if not (1 <= value <= 5):
            raise serializers.ValidationError("Оценка должна быть от 1 до 5 звезд.")
        return value


class ProductReviewSerializer(serializers.ModelSerializer):
    reviews = ReviewSerializer(many=True, read_only=True)
    average_rating = serializers.SerializerMethodField()
    display_image = serializers.CharField(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "title",
            "description",
            "price",
            "weight",
            "category",
            "category_name",
            "display_image",
            "image_url",
            "rating",
            "is_combo",
            "is_popular",
            "average_rating",
            "reviews",
        ]

    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(avg_stars=Avg("stars"))["avg_stars"]
        return round(avg or float(obj.rating or 4.9), 1)


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_title", "quantity", "price", "subtotal"]


class OrderItemCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False)
    title = serializers.CharField(required=False, allow_blank=True)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    quantity = serializers.IntegerField(default=1, min_value=1)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    raw_items = OrderItemCreateSerializer(many=True, write_only=True, required=False)
    delivery_type_display = serializers.CharField(read_only=True)
    payment_method_display = serializers.CharField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "customer_name",
            "customer_phone",
            "customer_telegram",
            "delivery_type",
            "delivery_type_display",
            "delivery_address",
            "payment_method",
            "payment_method_display",
            "comment",
            "promo_code",
            "discount_amount",
            "total_price",
            "status",
            "telegram_sent",
            "telegram_error",
            "items",
            "raw_items",
            "created_at",
        ]
        read_only_fields = ["id", "status", "discount_amount", "telegram_sent", "telegram_error", "created_at"]

    def validate_customer_phone(self, value):
        val = value.strip()
        if not val or len(val) < 6:
            raise serializers.ValidationError("Укажите корректный контактный номер телефона.")
        return val

    def create(self, validated_data):
        raw_items_data = validated_data.pop("raw_items", [])
        if validated_data.get("promo_code"):
            validated_data["promo_code"] = validated_data["promo_code"].strip().upper()
        order = Order.objects.create(**validated_data)

        calculated_total = 0
        for item_data in raw_items_data:
            product = None
            prod_id = item_data.get("product_id")
            if prod_id:
                product = Product.objects.filter(id=prod_id).first()

            item_title = item_data.get("title") or (product.title if product else "Блюдо")
            item_price = item_data.get("price") or (product.price if product else 0)
            item_qty = item_data.get("quantity", 1)

            OrderItem.objects.create(
                order=order,
                product=product,
                product_title=item_title,
                quantity=item_qty,
                price=item_price
            )
            calculated_total += float(item_price) * int(item_qty)

        if not order.total_price or float(order.total_price) <= 0:
            order.total_price = calculated_total
            order.save(update_fields=["total_price"])

        if order.promo_code:
            try:
                promo = PromoCode.objects.get(code=order.promo_code, is_active=True)
                valid, _ = promo.is_valid(calculated_total)
                if valid:
                    discount, final = promo.apply(calculated_total)
                    order.discount_amount = discount
                    order.total_price = final
                    promo.used_count += 1
                    promo.save(update_fields=["used_count"])
                    order.save(update_fields=["discount_amount", "total_price"])
            except PromoCode.DoesNotExist:
                pass

        return order


class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = ["id", "code", "discount_type", "discount_value", "min_order_amount", "is_active", "valid_until"]
        read_only_fields = ["id"]


class TelegramConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelegramConfig
        fields = [
            "id", "bot_token", "chat_id", "is_active",
            "mbank_number", "mbank_qr",
            "odengi_number", "odengi_qr",
            "megapay_number", "megapay_qr",
            "updated_at"
        ]
