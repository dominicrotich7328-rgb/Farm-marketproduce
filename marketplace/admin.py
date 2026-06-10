from django.contrib import admin

from .models import Order, Product, Seller, Category


@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'state', 'latitude', 'longitude', 'email', 'phone')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'city', 'state', 'email')
    fields = ('name', 'slug', 'bio', 'email', 'phone', 'city', 'state', 'latitude', 'longitude')

    class Media:
        css = {
            'all': (
                'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
            )
        }
        js = (
            'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
            'marketplace/js/admin-location.js',
        )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'featured') 
    list_filter = ('featured', 'category') 
    search_fields = ('name', 'description')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('product', 'buyer_name', 'buyer_email', 'quantity', 'created_at')
    search_fields = ('product__name', 'buyer_name', 'buyer_email')
