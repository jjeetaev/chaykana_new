from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from product import views as product_views

urlpatterns = [
    path('', product_views.index_view, name='home'),
    path('dashboard/', product_views.dashboard_view, name='dashboard'),
    path('kitchen/', product_views.kitchen_view, name='kitchen'),
    path('courier/', product_views.courier_view, name='courier'),
    path('order-status/', product_views.order_status_view, name='order-status'),
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path('api/v1/', include('product.urls')),
    path('api/v1/users/', include('users.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')
