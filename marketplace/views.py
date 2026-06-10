from decimal import Decimal
import json

from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CheckoutForm, PaymentForm
from .models import Order, Product, Seller

from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib import auth

from decimal import Decimal

from .mpesa import lipa_na_mpesa
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Product, Category
def _load_cart(request):
    return request.session.get('cart', {})


def _save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


def _cart_items(request):
    cart = _load_cart(request)
    cart_items = []
    total = Decimal('0.00')
    bad_ids =[]
    for pk_str, quantity in cart.items():
        try:
           pk = int(pk_str)
           product = Product.objects.get(pk=pk)
           subtotal = product.price * quantity
           cart_items.append({
            'product': product,
            'quantity': int(quantity),
            'subtotal': subtotal,
        })
           total += subtotal
        except Product.DoesNotExist:
           pass 
        except  (ValueError, Product.DoesNotExist):
            bad_ids.append(pk_str)
        except TypeError:
            bad_ids.append(pk_str) 
    if bad_ids:
                for bad_id in bad_ids:
                    cart.pop(bad_id, None)
                request.session['cart'] = cart
                request.session.modified = True

          
    return cart_items, total


def landing(request):
    return render(request, 'marketplace/landing.html')



def product_list(request, category=None):
    products = Product.objects.select_related('seller').all()
    
    # if category:
    #     products = products.filter(category_iexact=category)

    query = request.GET.get('q', '').strip()
    city = request.GET.get('city', '').strip()
    state = request.GET.get('state', '').strip()
    seller_slug = request.GET.get('seller', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    if city:
        products = products.filter(city__iexact=city)
    if state:
        products = products.filter(state__iexact=state)
    if seller_slug:
        products = products.filter(seller__slug=seller_slug)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    # Data for Leaflet map - must be JSON serializable

    products_for_map = products.values(
        'id', 
        'name', 
        'price', 
        'seller__latitude', 
        'seller__longitude',
        'seller__name'
    )
    product_data = list(products_for_map)
    categories = ['fruits', 'vegetables', 'dairy']

    cities = sorted(set(Product.objects.exclude(city__isnull=True).exclude(city='').values_list('city', flat=True)))
    states = sorted(set(Product.objects.exclude(state__isnull=True).exclude(state='').values_list('state', flat=True)))
    sellers = Seller.objects.order_by('name')
    context = {
        'products': products,
        'product_data': product_data,
        'cities': cities,
        'states': states,
        'sellers': sellers,
        'query': query,
        'city': city,
        'state': state,
        'seller_slug': seller_slug,
        'min_price': min_price,
        'max_price': max_price,
        'selected_category': category,
        'categories': categories,
    }
    return render(request, 'marketplace/product_list.html', context)

@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related('seller'), pk=pk)
    related_products = Product.objects.filter(seller=product.seller).exclude(pk=product.pk)[:4] if product.seller else []
    return render(request, 'marketplace/product_detail.html', {
        'product': product,
        'related_products': related_products,
    })


@login_required
def baringo_products(request):
    products = Product.objects.filter(
        Q(state__icontains='baringo') | Q(city__icontains='baringo')
    ).order_by('-created_at')
    return render(request, 'products.html', {
        'products': products,
    })

@login_required
def products_more(request):
    """Paginated view showing more products."""
    products = Product.objects.select_related('seller').order_by('-created_at')
    page = request.GET.get('page', 1)
    paginator = Paginator(products, 12)
    try:
        products_page = paginator.page(page)
    except PageNotAnInteger:
        products_page = paginator.page(1)
    except EmptyPage:
        products_page = paginator.page(paginator.num_pages)

    product_data = list(
        products_page.object_list.values(
            'id',
            'name',
            'address',
            'city',
            'state',
            'price',
            'seller__latitude',
            'seller__longitude',
        )
    )

    return render(request, 'marketplace/products_more.html', {
        'products_page': products_page,
        'product_data': product_data,
    })


def seller_detail(request, slug):
    seller = get_object_or_404(Seller, slug=slug)
    products = seller.products.all()
    product_data = list(
        products.values(
            'id',
            'name',
            'address',
            'city',
            'state',
            'price',
            'latitude',
            'longitude',
        )
    )
    return render(request, 'marketplace/seller_detail.html', {
        'seller': seller,
        'products': products,
        'product_data': product_data,
    })


def checkout(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.product = product
            order.save()
            return redirect('order_success', order_id=order.pk)
    else:
        form = CheckoutForm(initial={'quantity': 1})

    return render(request, 'marketplace/checkout.html', {
        'product': product,
        'form': form,
    })


def cart_view(request):
    result = _cart_items(request)
    if isinstance(result, tuple):
        cart_items, total = result
    else:
        cart_items = result
        total = 0

    return render(request, 'marketplace/cart.html', {
        'cart_items': cart_items,
        'total': total,
    })

@login_required
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)
    quantity = 1
    if request.method == 'POST':
        try:
            quantity = max(1, int(request.POST.get('quantity', 1)))
        except (TypeError, ValueError):
            quantity = 1
    cart = _load_cart(request)
    product_key = str(product.id)
    cart[product_key] = cart.get(product_key, 0) + quantity
    _save_cart(request, cart)
    return redirect('cart_view')


def remove_from_cart(request, pk):
    cart = _load_cart(request)
    cart.pop(str(pk), None)
    _save_cart(request, cart)
    return redirect('cart_view')


def update_cart(request):
    if request.method == 'POST':
        cart = _load_cart(request)
        for key, value in request.POST.items():
            if key.startswith('quantity_'):
                product_id = key.replace('quantity_', '')
                try:
                    quantity = int(value)
                except (TypeError, ValueError):
                    quantity = 0
                if quantity > 0:
                    cart[product_id] = quantity
                else:
                    cart.pop(product_id, None)
        _save_cart(request, cart)
    return redirect('cart_view')



@login_required
def payment(request):
    cart = request.session.get('cart', {})
    if not cart:
        return redirect('cart_view')
    
    total = sum(Product.objects.get(id=int(pid)).price * qty for pid, qty in cart.items())
    
    if request.method == 'POST':
        phone = request.POST.get('phone')  # 2547xxxxxxxx
        
    
        # response = lipa_na_mpesa(phone, total, 1)
        
        # if response.get('ResponseCode') == '0':
        #     request.session['CheckoutRequestID'] = response['CheckoutRequestID']
        #     request.session['cart_data'] = cart
        #     messages.success(request, 'Check your phone and enter M-Pesa PIN')
        #     return redirect('payment_pending')
        # else:
        #     messages.error(request, 'Payment failed. Try again.')
    
    return render(request, 'marketplace/payment.html', {'total': total})

@csrf_exempt 
def mpesa_callback(request):
    # Safaricom anatumia hii kurudisha response
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

@login_required
def payment_pending(request):
    return render(request, 'marketplace/payment_pending.html')


@login_required
def payment_success(request):
    order_ids = request.session.pop('last_payment_orders', [])
    orders = Order.objects.filter(id__in=order_ids)
    if not orders:
        return redirect('product_list')

    total = sum(order.total_amount for order in orders)
    return render(request, 'marketplace/payment_success.html', {
        'orders': orders,
        'total': total,
    })


def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    return render(request, 'marketplace/order_success.html', {
        'order': order,
    })

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Account created successfully.')
            login(request, user)
            return redirect('products')
    else:
        form = UserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})

def login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        if User is not None:
            auth.login(request, User)
            messages.success(request, "Logged in successfully!")
            return redirect('products')
            




def home(request):
        products = Product.objects.all()
        categories = Category.objects.all()[:6]
        featured = Product.objets.filfter(featured=True)[:4]
        return render(request, 'marketplace/home.html', {
            'categories':categories,
            'featured':featured
        })

def products_by_category(request, slug):
    category = Category.objects.get(slug=slug)
    products = Product.objects.filter(category=category)
    return render(request, 'category.html', {'category': category, 'products': products})