from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('home/', views.home, name='home'),

    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),

    path('products/', views.product_list, name='product_list'),
    path('products/<str:category>/', views.product_list, name='product_category'),
    
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('product/<int:pk>/add-to-cart/', views.add_to_cart, name='cart_add'),
    path('product/<int:pk>/checkout/', views.checkout, name='checkout'),
    
    path('cart/', views.cart_view, name='cart_view'),
    path('cart/update/<int:pk>/', views.update_cart, name='cart_update'),  
    path('cart/remove/<int:pk>/', views.remove_from_cart, name='cart_remove'),
    
    path('cart/payment/', views.payment, name='payment'),
    path('payment/success/', views.payment_success, name='payment_success'),
    path('payment/pending/', views.payment_pending, name='payment_pending'), 
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    
    path('seller/<slug:slug>/', views.seller_detail, name='seller_detail'),
    path('order/success/<int:order_id>/', views.order_success, name='order_success'),
]
