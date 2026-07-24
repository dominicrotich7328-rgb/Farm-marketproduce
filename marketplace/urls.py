from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Landing & Home
    path('', views.landing, name='landing'),
    path('home/', views.home, name='home'),

    # Authentication
    path('redirect/', views.role_redirect, name='role_redirect'),
    path('login/', views.login_view, name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),

    # Password reset
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),

    # Products
    path('products/', views.product_list, name='product_list'),
    path('products/<str:category>/', views.product_list, name='product_category'),
    path('products-more/', views.products_more, name='products_more'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),

    # Product management (seller only)
    path('product/add/', views.add_product, name='add_product'),
    path('product/<int:pk>/edit/', views.edit_product, name='edit_product'),
    path('product/<int:pk>/delete/', views.delete_product, name='delete_product'),


    # Cart
    path('cart/', views.cart_view, name='cart_view'),
    path('product/<int:pk>/add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:item_id>/', views.remove_cart, name='remove_cart'),

    # Checkout & Orders
    path('checkout/', views.checkout_cart, name='checkout_cart'),
    path('order-success/<int:order_id>/', views.order_success, name='order_success'),
    path('orders/', views.orders_list, name='orders_list'),
    path('orders/<int:order_id>/update/', views.update_order_status, name='update_order_status'),

    # Payment
    path('payment/<int:order_id>/', views.initiate_payment, name='initiate_payment'),
    path('payment/pending/', views.payment_pending, name='payment_pending'),
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),

    # Seller routes (specific first)
    path('seller/orders/', views.orders_list, name='seller_orders'),
    path('seller/orders/<int:order_id>/', views.order_success, name='order_success'),
    path('seller/orders/<int:order_id>/complete/', views.mark_order_completed, name='mark_order_completed'),
    path('seller/orders/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),

    path('seller/products/', views.my_products, name='seller_products'),
    path('messages/', views.messages, name='messages'),

    # Seller detail (generic last)
    path('seller/<slug:slug>/', views.seller_detail, name='seller_detail'),

    # Dashboards
    path('dashboard/', views.dashboard, name='dashboard'),  # unified redirect view
    path('buyer-dashboard/', views.buyer_dashboard, name='buyer_dashboard'),
    path('seller-dashboard/', views.seller_dashboard, name='seller_dashboard'),

    # Notifications
    path('notifications/read/<int:note_id>/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/delete/<int:note_id>/', views.delete_notification, name='delete_notification'),

    # Account management
    path('account/settings/', views.account_settings, name='account_settings'),

]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


