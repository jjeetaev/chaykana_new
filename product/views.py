from django.shortcuts import render
from django.db.models import Count, Q
from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Category, Product, Review, Order, TelegramConfig, PromoCode
from .serializers import (
    CategorySerializer,
    ProductSerializer,
    ReviewSerializer,
    ProductReviewSerializer,
    OrderSerializer,
    TelegramConfigSerializer,
)
from .telegram import send_telegram_order, test_telegram_connection, get_telegram_credentials


def dashboard_view(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path(), login_url="/admin/login/")
    return render(request, "dashboard.html")


def kitchen_view(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path(), login_url="/admin/login/")
    return render(request, "kitchen.html")


def courier_view(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path(), login_url="/admin/login/")
    return render(request, "courier.html")


def order_status_view(request):
    initial_query = (request.GET.get("q") or request.GET.get("id") or "").strip()
    return render(request, "order_status.html", {"initial_query": initial_query})


def index_view(request):
    categories = Category.objects.all().order_by("order", "id")
    products = Product.objects.filter(is_active=True).select_related("category")
    combo_product = Product.objects.filter(is_active=True, is_combo=True).first()
    if not combo_product and products.exists():
        combo_product = products.first()

    reviews = Review.objects.select_related("product").all().order_by("-created")[:12]

    bot_token, chat_id, is_active = get_telegram_credentials()
    bot_configured = bool(bot_token and chat_id and is_active)

    tg_config = TelegramConfig.objects.first()
    mbank_num = tg_config.mbank_number if tg_config and tg_config.mbank_number else "+996 (700) 555-777"
    odengi_num = tg_config.odengi_number if tg_config and tg_config.odengi_number else "+996 (700) 555-777"
    megapay_num = tg_config.megapay_number if tg_config and tg_config.megapay_number else "+996 (700) 555-777"

    mbank_qr_url = tg_config.mbank_qr.url if tg_config and tg_config.mbank_qr else ""
    odengi_qr_url = tg_config.odengi_qr.url if tg_config and tg_config.odengi_qr else ""
    megapay_qr_url = tg_config.megapay_qr.url if tg_config and tg_config.megapay_qr else ""

    context = {
        "categories": categories,
        "products": products,
        "combo_product": combo_product,
        "reviews": reviews,
        "bot_configured": bot_configured,
        "bot_token_masked": (bot_token[:6] + "..." + bot_token[-4:]) if len(bot_token) > 10 else ("Активен" if bot_token else ""),
        "chat_id": chat_id,
        "mbank_number": mbank_num,
        "odengi_number": odengi_num,
        "megapay_number": megapay_num,
        "mbank_qr_url": mbank_qr_url,
        "odengi_qr_url": odengi_qr_url,
        "megapay_qr_url": megapay_qr_url,
    }
    return render(request, "index.html", context)


class CategoryListCreateView(generics.ListCreateAPIView):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.annotate(products_count=Count("products")).order_by("order", "id")

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Category.objects.annotate(products_count=Count("products"))
    serializer_class = CategorySerializer
    lookup_field = "id"

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class ProductListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    def get_queryset(self):
        qs = Product.objects.select_related("category").filter(is_active=True)
        cat_id = self.request.query_params.get("category")
        search = self.request.query_params.get("search")
        is_combo = self.request.query_params.get("combo")

        if cat_id:
            qs = qs.filter(category_id=cat_id)
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search))
        if is_combo:
            qs = qs.filter(is_combo=True)
        return qs


class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.prefetch_related("reviews").all()
    serializer_class = ProductSerializer
    lookup_field = "id"

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class ReviewListCreateView(generics.ListCreateAPIView):
    queryset = Review.objects.select_related("product").all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.AllowAny]


class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    lookup_field = "id"
    permission_classes = [permissions.AllowAny]


class ProductsWithReviewsListView(generics.ListAPIView):
    queryset = Product.objects.prefetch_related("reviews").filter(is_active=True)
    serializer_class = ProductReviewSerializer
    permission_classes = [permissions.AllowAny]


class OrderListCreateView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    def get_queryset(self):
        return Order.objects.prefetch_related("items").all().order_by("-created_at")

    def perform_create(self, serializer):
        order = serializer.save()
        send_telegram_order(order)
        return order


class OrderDetailView(generics.RetrieveAPIView):
    queryset = Order.objects.prefetch_related("items").all()
    serializer_class = OrderSerializer
    lookup_field = "id"
    permission_classes = [permissions.AllowAny]


def _serialize_tracked_order(order):
    status_labels = dict(Order.STATUS_CHOICES)
    return {
        "id": order.id,
        "customer_name": order.customer_name,
        "status": order.status,
        "status_display": status_labels.get(order.status, order.status),
        "delivery_type": order.delivery_type,
        "delivery_type_display": order.delivery_type_display,
        "payment_method_display": order.payment_method_display,
        "promo_code": order.promo_code,
        "discount_amount": float(order.discount_amount),
        "total_price": float(order.total_price),
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "items": [
            {
                "product_title": item.product_title,
                "quantity": item.quantity,
                "price": float(item.price),
                "subtotal": float(item.subtotal),
            }
            for item in order.items.all()
        ],
    }


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def order_track_api(request):
    raw_q = (request.GET.get("q") or request.GET.get("id") or "").strip()
    q = raw_q.lstrip("#").strip()

    if not q:
        return Response(
            {"error": "Укажите номер заказа или номер телефона"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    matched = []
    if q.isdigit() and len(q) <= 6:
        order = Order.objects.prefetch_related("items").filter(id=int(q)).first()
        if order:
            matched = [order]

    if not matched:
        digits = "".join(ch for ch in q if ch.isdigit())
        if len(digits) < 4 and not q.isdigit():
            return Response(
                {"error": "Введите номер заказа (например, 1) или минимум 4 цифры телефона"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(digits) >= 4:
            recent_orders = Order.objects.prefetch_related("items").order_by("-created_at")[:200]
            matched = [
                o for o in recent_orders
                if digits in "".join(ch for ch in o.customer_phone if ch.isdigit())
            ][:5]

    if not matched:
        return Response(
            {"error": "Заказ не найден. Проверьте номер заказа или телефон."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response({
        "orders": [_serialize_tracked_order(o) for o in matched]
    })


@api_view(["POST"])
@permission_classes([permissions.IsAdminUser])
def order_change_status(request, id):
    try:
        order = Order.objects.get(id=id)
    except Order.DoesNotExist:
        return Response({"error": "Заказ не найден"}, status=status.HTTP_404_NOT_FOUND)

    new_status = request.data.get("status", "").strip()
    valid_statuses = [s[0] for s in Order.STATUS_CHOICES]
    if new_status not in valid_statuses:
        return Response(
            {"error": f"Недопустимый статус. Допустимые: {valid_statuses}"},
            status=status.HTTP_400_BAD_REQUEST
        )

    old_status = order.status
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])

    try:
        import requests as req_lib
        bot_token, chat_id, is_active = get_telegram_credentials()
        if bot_token and chat_id and is_active:
            status_emoji = {
                "confirmed": "✅", "cooking": "👨‍🍳", "delivering": "🚗",
                "completed": "🏁", "cancelled": "❌",
            }
            emoji = status_emoji.get(new_status, "🔄")
            status_labels = dict(Order.STATUS_CHOICES)
            msg = (
                f"{emoji} <b>Статус заказа #{order.id} изменён</b>\n"
                f"<b>{status_labels.get(old_status, old_status)}</b> → "
                f"<b>{status_labels.get(new_status, new_status)}</b>\n"
                f"Клиент: {order.customer_name} | {order.customer_phone}"
            )
            req_lib.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"},
                timeout=5
            )

        if order.customer_telegram and bot_token:
            customer_chat = order.customer_telegram.strip()
            if not customer_chat.startswith("@") and not customer_chat.lstrip("-").isdigit():
                customer_chat = "@" + customer_chat
            customer_msgs = {
                "confirmed": f"✅ Ваш заказ #{order.id} принят в работу! Уже готовим для вас.",
                "cooking": f"👨‍🍳 Ваш заказ #{order.id} готовится на кухне. Скоро будет готов!",
                "delivering": f"🚗 Ваш заказ #{order.id} уже в пути! Курьер скоро приедет.",
                "completed": f"🏁 Ваш заказ #{order.id} выполнен. Приятного аппетита! Спасибо, что выбрали Чайхану «Пиала» 🍵",
                "cancelled": f"❌ Ваш заказ #{order.id} отменён. Если есть вопросы — позвоните нам.",
            }
            cust_msg = customer_msgs.get(new_status)
            if cust_msg:
                req_lib.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    json={"chat_id": customer_chat, "text": cust_msg},
                    timeout=5
                )
    except Exception:
        pass

    serializer = OrderSerializer(order)
    return Response({"ok": True, "order": serializer.data})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def validate_promo_code(request):
    code = request.data.get("code", "").strip().upper()
    try:
        amount = float(request.data.get("amount", 0))
    except (TypeError, ValueError):
        amount = 0.0

    if not code:
        return Response({"valid": False, "message": "Укажите код"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        promo = PromoCode.objects.get(code=code)
    except PromoCode.DoesNotExist:
        return Response({"valid": False, "message": "Промокод не найден"}, status=status.HTTP_404_NOT_FOUND)

    is_valid, msg = promo.is_valid(amount)
    if not is_valid:
        return Response({"valid": False, "message": msg})

    discount, final = promo.apply(amount)
    return Response({
        "valid": True,
        "code": promo.code,
        "discount_type": promo.discount_type,
        "discount_value": float(promo.discount_value),
        "discount_amount": discount,
        "final_amount": final,
        "message": f"Скидка {promo.discount_value}{'%' if promo.discount_type == 'percent' else ' сом'} применена!"
    })


class TelegramConfigView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        config = TelegramConfig.objects.first()
        token, chat_id, is_active = get_telegram_credentials()
        return Response({
            "bot_token": token,
            "masked_token": (token[:6] + "..." + token[-4:]) if len(token) > 10 else token,
            "chat_id": chat_id,
            "is_active": is_active,
            "is_configured": bool(token and chat_id and is_active),
            "mbank_number": config.mbank_number if config else "+996 (700) 555-777",
            "odengi_number": config.odengi_number if config else "+996 (700) 555-777",
            "megapay_number": config.megapay_number if config else "+996 (700) 555-777",
            "mbank_qr_url": config.mbank_qr.url if config and config.mbank_qr else "",
            "odengi_qr_url": config.odengi_qr.url if config and config.odengi_qr else "",
            "megapay_qr_url": config.megapay_qr.url if config and config.megapay_qr else "",
        })

    def post(self, request):
        bot_token = str(request.data.get("bot_token", "")).strip()
        chat_id = str(request.data.get("chat_id", "")).strip()
        is_active_raw = request.data.get("is_active", True)
        is_active = is_active_raw if isinstance(is_active_raw, bool) else str(is_active_raw).lower() in ("true", "1", "on", "yes")

        mbank_number = str(request.data.get("mbank_number", "")).strip()
        odengi_number = str(request.data.get("odengi_number", "")).strip()
        megapay_number = str(request.data.get("megapay_number", "")).strip()

        config, _ = TelegramConfig.objects.get_or_create(id=1)
        if bot_token:
            config.bot_token = bot_token
        if chat_id:
            config.chat_id = chat_id
        if mbank_number:
            config.mbank_number = mbank_number
        if odengi_number:
            config.odengi_number = odengi_number
        if megapay_number:
            config.megapay_number = megapay_number

        if "mbank_qr" in request.FILES:
            config.mbank_qr = request.FILES["mbank_qr"]
        if "odengi_qr" in request.FILES:
            config.odengi_qr = request.FILES["odengi_qr"]
        if "megapay_qr" in request.FILES:
            config.megapay_qr = request.FILES["megapay_qr"]

        config.is_active = is_active
        config.save()

        test_success = False
        test_msg = ""
        if config.bot_token and config.chat_id and config.is_active:
            test_success, test_msg = test_telegram_connection(config.bot_token, config.chat_id)

        return Response({
            "message": "Настройки успешно сохранены!",
            "test_success": test_success,
            "test_message": test_msg,
            "is_configured": bool(config.bot_token and config.chat_id and config.is_active),
            "mbank_qr_url": config.mbank_qr.url if config.mbank_qr else "",
            "odengi_qr_url": config.odengi_qr.url if config.odengi_qr else "",
            "megapay_qr_url": config.megapay_qr.url if config.megapay_qr else "",
        }, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def telegram_webhook(request):
    data = request.data
    callback_query = data.get("callback_query")
    if callback_query:
        from .telegram import handle_telegram_callback
        _, msg = handle_telegram_callback(callback_query)
        return Response({"status": "ok", "message": msg})
    return Response({"status": "ok"})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def test_telegram_api(request):
    bot_token = request.data.get("bot_token", "").strip()
    chat_id = request.data.get("chat_id", "").strip()

    if not bot_token or not chat_id:
        token, cid, _ = get_telegram_credentials()
        bot_token = bot_token or token
        chat_id = chat_id or cid

    if not bot_token or not chat_id:
        return Response(
            {"error": "Укажите токен бота и chat ID для проверки связи."},
            status=status.HTTP_400_BAD_REQUEST
        )

    ok, message = test_telegram_connection(bot_token, chat_id)
    if ok:
        return Response({"status": "success", "message": message})
    return Response({"status": "error", "message": message}, status=status.HTTP_400_BAD_REQUEST)
