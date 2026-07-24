from django.contrib import admin
from .models import Order, Product, Seller, Category, Profile, OrderItem

@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'state', 'latitude', 'longitude', 'email', 'phone')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'city', 'state', 'email')
    list_filter = ('state', 'city')
    fields = ('name', 'slug', 'bio', 'email', 'phone', 'city', 'state', 'latitude', 'longitude')

    class Media:
        css = {'all': ('https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',)}
        js = (
            'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
            'marketplace/js/admin-location.js',
        )

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'seller', 'price', 'featured', 'category')
    list_filter = ('featured', 'category')
    search_fields = ('name', 'description', 'seller__name')
    ordering = ('-featured', 'name')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'buyer_name', 'buyer_email', 'total', 'status', 'created_at')
    search_fields = ('buyer_name', 'buyer_email')
    list_filter = ('status', 'created_at')
    readonly_fields = ['total', 'created_at']

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'price')
    search_fields = ('order__buyer_name', 'product__name')
    list_filter = ('order',)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    list_filter = ('role',)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


