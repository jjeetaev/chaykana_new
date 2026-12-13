from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from product.models import Category, Product, Review, PromoCode, TelegramConfig


class Command(BaseCommand):
    help = "Наполняет базу данных меню Чайханы «Пиала», промокодами, отзывами и администратором"

    def handle(self, *args, **options):
        User = get_user_model()
        if not User.objects.filter(email="admin@chaykhana.ru").exists():
            User.objects.create_superuser(
                email="admin@chaykhana.ru",
                phone_number="+996700555777",
                password="admin"
            )
            self.stdout.write(self.style.SUCCESS("Создан админ: admin@chaykhana.ru / admin"))

        categories_data = [
            ("Плов и горячее", "plov", "fa-bowl-rice", 1),
            ("Шашлыки и мангал", "shashlik", "fa-fire-flame-curved", 2),
            ("Супы и шорпо", "soups", "fa-mug-saucer", 3),
            ("Выпечка из тандыра", "tandyr", "fa-bread-slice", 4),
            ("Салаты и закуски", "salads", "fa-leaf", 5),
            ("Чай и напитки", "tea", "fa-mug-hot", 6),
            ("Восточные сладости", "desserts", "fa-cookie-bite", 7),
        ]

        cats = {}
        for name, slug, icon, order in categories_data:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={"slug": slug, "icon": icon, "order": order}
            )
            cats[slug] = cat

        products_data = [
            ("plov", "Ханский обеденный сет «Чайхана Комбо»", "Праздничный плов с казы, 2 самсы из тандыра, свежий салат ачичук и чайник ташкентского чая.", 690, "750 г", "https://images.unsplash.com/photo-1633945274405-b6c8069047b0?auto=format&fit=crop&w=700&q=80", 4.9, True, True),
            ("plov", "Плов Праздничный с казы и нутом", "Приготовлен в чугунном казане на живом огне из риса лазер, жёлтой моркови, баранины и казы.", 420, "400 г", "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("plov", "Лагман по-уйгурски тянутый", "Домашняя тянутая лапша с сочной говядиной, болгарским перцем, джусаем и ароматными специями.", 380, "450 г", "https://images.unsplash.com/photo-1555126634-323283e090fa?auto=format&fit=crop&w=700&q=80", 4.8, False, True),
            ("plov", "Манты с рубленой говядиной (5 шт.)", "Сочные паровые манты из тонкого теста с рубленным мясом, луком и зирой.", 340, "380 г", "https://images.unsplash.com/photo-1496116218417-1a781b1c416c?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("plov", "Куурдак из молодой баранины", "Обжаренная баранина с картофелем, луком и свежей зеленью по традиционному рецепту.", 490, "380 г", "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("plov", "Казан-кебаб с молодым картофелем", "Томлёная в казане баранина с румяным картофелем, зирой и маринованным луком.", 540, "420 г", "https://images.unsplash.com/photo-1529692236671-f1f6cf9683ba?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("plov", "Дымляма из баранины с овощами", "Ароматное тушёное мясо с капустой, болгарским перцем, морковью и картофелем в собственном соку.", 460, "450 г", "https://images.unsplash.com/photo-1547592166-23ac45744acd?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("plov", "Чучвара жареная по-домашнему", "Хрустящие золотистые пельмени с говядиной, подаются с острым соусом лазджан и сметаной.", 310, "300 г", "https://images.unsplash.com/photo-1496116218417-1a781b1c416c?auto=format&fit=crop&w=700&q=80", 4.8, False, False),

            ("shashlik", "Шашлык из бараньей мякоти", "Сочные кусочки мякоти ягнёнка на берёзовых углях с маринованным луком и лавашом.", 450, "250 г", "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("shashlik", "Люля-кебаб фирменный на углях", "Нежный рубленый кебаб из баранины и говядины с кинзой и гранатовым соусом.", 360, "220 г", "https://images.unsplash.com/photo-1529193591184-b1d58069ecdd?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("shashlik", "Каре ягнёнка на мангале", "Нежные бараньи рёбрышки с дымком, подаются с томатным соусом и зеленью.", 580, "300 г", "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("shashlik", "Шашлык из говяжьей вырезки", "Нежные кусочки отборной говядины на углях с ароматным дымком и свежим луком.", 480, "250 г", "https://images.unsplash.com/photo-1558030006-450675393462?auto=format&fit=crop&w=700&q=80", 4.9, False, False),
            ("shashlik", "Шашлык из куриных крылышек", "Румяные крылышки в пряном медово-горчичном маринаде, приготовленные на углях.", 320, "300 г", "https://images.unsplash.com/photo-1527477396000-e27163b481c2?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("shashlik", "Овощи-гриль на мангале", "Запечённые на углях баклажаны, кабачки, болгарский перец и томаты с зеленью.", 230, "280 г", "https://images.unsplash.com/photo-1592417817098-8fd3d9eb14a5?auto=format&fit=crop&w=700&q=80", 4.7, False, False),

            ("soups", "Шорпо из баранины на косточке", "Наваристый бульон с крупным картофелем, морковью, болгарским перцем и зеленью.", 320, "400 мл", "https://images.unsplash.com/photo-1547592166-23ac45744acd?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("soups", "Мастава — сытный суп с рисом", "Традиционный восточный суп с говядиной, рисом, овощами и заправкой из сузьмы.", 310, "400 мл", "https://images.unsplash.com/photo-1603105037880-880cd4edfb0d?auto=format&fit=crop&w=700&q=80", 4.7, False, False),
            ("soups", "Чучвара в бульоне с зеленью", "Домашние пельмени в прозрачном говяжьем бульоне со свежей кинзой и сузьмой.", 290, "380 мл", "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=700&q=80", 4.8, False, False),

            ("tandyr", "Самса тандырная с говядиной", "Хрустящее слоёное тесто, запечённое на стенках глиняного тандыра с сочной начинкой.", 110, "140 г", "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("tandyr", "Самса с тыквой и зеленью", "Нежная ароматная самса из тандыра со сладкой тыквой, луком и чёрным перцем.", 95, "140 г", "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("tandyr", "Лепёшка патыр с кунжутом", "Горячая хрустящая лепёшка прямо из тандыра с золотистой корочкой.", 70, "280 г", "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=700&q=80", 4.9, False, False),
            ("tandyr", "Каттама слоёная с луком", "Традиционная хрустящая слоёная лепёшка, жаренная с зелёным луком.", 150, "250 г", "https://images.unsplash.com/photo-1586444248902-2f64eddc13df?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("tandyr", "Чебурек с говядиной (2 шт.)", "Сочные хрустящие чебуреки с рубленой говядиной и зеленью.", 220, "260 г", "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=700&q=80", 4.8, False, False),

            ("salads", "Салат «Ачичук» к плову", "Тонко нарезанные спелые томаты, сладкий красный лук, свежая зелень и капля ароматного масла.", 160, "200 г", "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("salads", "Салат «Ташкент» фирменный", "Нежная отварная говядина, зелёная редька, хрустящий лук фри, перепелиное яйцо и сметанная заправка.", 290, "250 г", "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("salads", "Салат «Бахор» весенний", "Свежие огурцы, помидоры, брынза, красный лук и зелень с оливковым маслом.", 220, "230 г", "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=700&q=80", 4.8, False, False),

            ("tea", "Чай Ташкентский цитрусовый со специями", "Чайник ароматного зелёного и чёрного чая с лимоном, апельсином, мятой и наватом.", 220, "800 мл", "https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=700&q=80", 4.9, False, True),
            ("tea", "Чай Облепиховый с мёдом и имбирём", "Витаминный согревающий чай из горной облепихи с мёдом и пряным имбирём.", 240, "800 мл", "https://images.unsplash.com/photo-1576092768241-dec231879fc3?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("tea", "Айран домашний со льдом", "Освежающий традиционный кисломолочный напиток с мятой и укропом.", 120, "350 мл", "https://images.unsplash.com/photo-1556679343-c7306c1976bc?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("tea", "Компот из сухофруктов (1 л)", "Домашний компот из урюка, изюма, чернослива и сушёных яблок.", 190, "1000 мл", "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=700&q=80", 4.9, False, False),
            ("tea", "Лимонад «Тархун и мята» (1 л)", "Освежающий домашний лимонад со свежим эстрагоном, лаймом и мятой.", 230, "1000 мл", "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=700&q=80", 4.8, False, False),

            ("desserts", "Пахлава медовая с грецким орехом", "Тончайшие слои теста, пропитанные горным мёдом и дроблёным грецким орехом.", 210, "150 г", "https://images.unsplash.com/photo-1519676867240-f03562e64548?auto=format&fit=crop&w=700&q=80", 4.9, False, False),
            ("desserts", "Чак-чак домашний с мёдом", "Хрустящие золотистые кусочки теста в натуральном цветочном мёде.", 180, "160 г", "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=700&q=80", 4.8, False, False),
            ("desserts", "Восточное ассорти к чаю", "Кристаллический сахар нават, отборная курага, изюм и грецкие орехи.", 250, "200 г", "https://images.unsplash.com/photo-1541599188778-cdc73298e8fd?auto=format&fit=crop&w=700&q=80", 4.9, False, False),
        ]

        first_prod = None
        for cat_slug, title, desc, price, weight, img, rating, is_combo, is_pop in products_data:
            prod, _ = Product.objects.get_or_create(
                title=title,
                defaults={
                    "category": cats[cat_slug],
                    "description": desc,
                    "price": price,
                    "weight": weight,
                    "image_url": img,
                    "rating": rating,
                    "is_combo": is_combo,
                    "is_popular": is_pop,
                    "is_active": True,
                }
            )
            if first_prod is None:
                first_prod = prod

        if first_prod and Review.objects.count() == 0:
            Review.objects.create(product=first_prod, author_name="Азамат", text="Очень вкусный плов, привезли горячим за 35 минут!", stars=5)
            Review.objects.create(product=first_prod, author_name="Айгуль", text="Самса из тандыра просто тает во рту, заказываем всей семьёй.", stars=5)
            Review.objects.create(product=first_prod, author_name="Темирлан", text="Ташкентский чай и шашлык на высоте, спасибо поварам!", stars=5)

        PromoCode.objects.get_or_create(
            code="PIALA20",
            defaults={"discount_type": "percent", "discount_value": 20, "min_order_amount": 500, "is_active": True}
        )
        PromoCode.objects.get_or_create(
            code="WELCOME",
            defaults={"discount_type": "fixed", "discount_value": 100, "min_order_amount": 300, "is_active": True}
        )
        TelegramConfig.objects.get_or_create(id=1)

        self.stdout.write(self.style.SUCCESS("База данных Чайханы «Пиала» успешно наполнена!"))
