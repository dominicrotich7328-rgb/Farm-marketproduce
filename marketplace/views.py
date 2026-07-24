import json
from decimal import Decimal

from django import forms
from django.contrib import auth, messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt

from .forms import CheckoutForm, PaymentForm, ProductForm
from .models import CartItem, Category, Notification, Order, OrderItem, Payment, Product, Profile, Seller
from .mpesa import lipa_na_mpesa
from .utils import _cart_items, _save_cart
from .models import Notification
from django.contrib import messages



def product_list(request, category=None):
    products = Product.objects.all()
    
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

# --- Landing page ---
def landing(request):
    return render(request, 'marketplace/landing.html')

@login_required
def payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Trigger M-Pesa STK Push
    response = initiate_mpesa_stk_push(order)

    # Save checkout ID for callback matching
    Payment.objects.create(
        order=order,
        phone_number=request.POST.get("phone_number"),
        amount=order.total,
        status="Processing",
        checkout_id=response["CheckoutRequestID"]
    )

    # Redirect back to cart or success page immediately
    return redirect("checkout_success")

@login_required
def initiate_payment(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)

    if request.method == "POST":
        phone = request.POST.get("phone_number")

        payment = Payment.objects.create(
            order=order,
            phone_number=phone,
            amount=order.total,
            status="Pending"
        )

        # 🔗 Trigger M‑Pesa STK Push here
        # Example: lipa_na_mpesa(phone, order.total, order.id)

        messages.success(request, "Check your phone and enter M‑Pesa PIN.")
        return redirect("payment_pending")

    return render(request, "marketplace/payment_form.html", {"order": order})

@csrf_exempt
def mpesa_callback(request):
    data = json.loads(request.body.decode("utf-8"))
    result_code = data["Body"]["stkCallback"]["ResultCode"]
    checkout_id = data["Body"]["stkCallback"]["CheckoutRequestID"]

    try:
        payment = Payment.objects.get(checkout_id=checkout_id)
    except Payment.DoesNotExist:
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment not found"})

    if result_code == 0:
        payment.status = "Completed"
        payment.save()

        order = payment.order
        order.status = "Completed"
        order.save()

        return JsonResponse({"ResultCode": 0, "ResultDesc": "Payment recorded"})
    else:
        payment.status = "Failed"
        payment.save()
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Payment failed"})

@login_required
def payment_pending(request):
    return render(request, "marketplace/cart.html")

@login_required
def payment_success(request):
    order_ids = request.session.pop('last_payment_orders', [])
    orders = Order.objects.filter(id__in=order_ids)
    if not orders:
        return redirect('product_list')

    total = sum(order.total_amount for order in orders)

    # Send notifications for each order
    for order in orders:
        Notification.objects.create(
            user=request.user,
            message=f"Payment for {order.product.name} was successful."
        )
        Notification.objects.create(
            user=order.product.seller,
            message=f"Payment received for {order.product.name} ordered by {order.buyer_name}."
        )

    return render(request, 'marketplace/payment_success.html', {
        'orders': orders,
        'total': total,
    })

    return render(request, 'marketplace/orders_list.html', {'orders': orders})

def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        password2 = request.POST['password2']
        role = request.POST['role']

        if password != password2:
            return render(request, 'marketplace/register.html', {'error': 'Passwords do not match'})

        if User.objects.filter(username=username).exists():
            return render(request, 'marketplace/register.html', {'error': 'Username already taken'})

        user = User.objects.create_user(username=username, password=password)
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.role = role
        profile.save()

        if role == 'seller':
            Seller.objects.get_or_create(user=user, defaults={'name': username})

        login(request, user)

        if role == 'seller':
            return redirect('seller_dashboard')
        else:
            return redirect('buyer_dashboard')

    return render(request, 'marketplace/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('dashboard')  # always go to dashboard
        else:
            return render(request, 'marketplace/login.html', {'error': 'Invalid credentials'})

    return render(request, 'marketplace/login.html')

def home(request):
    featured = Product.objects.filter(featured=True)[:4]
    categories = Category.objects.all()
    return render(request, "marketplace/home.html", {
        "featured": featured,
        "categories": categories,
    })

def products_by_category(request, slug):
    category = Category.objects.get(slug=slug)
    products = Product.objects.filter(category=category)
    return render(request, 'category.html', {'category': category, 'products': products})

@login_required
def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user.seller  # link to seller
            product.save()
            messages.success(request, 'Product added successfully!')
            return redirect('seller_dashboard')
    else:
        form = ProductForm()

    return render(request, 'marketplace/add_product.html', {'form': form})

@login_required
def dashboard(request):
    # Automatically redirect based on user role
    if hasattr(request.user, "seller_profile"):
        return redirect("seller_dashboard")
    else:
        return redirect("buyer_dashboard")

@login_required
def edit_product(request, pk):
    seller = Seller.objects.get(user=request.user)
    product = get_object_or_404(Product, pk=pk, seller=seller)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated successfully!")
            return redirect('seller_products')
    else:
        form = ProductForm(instance=product)

    return render(request, 'marketplace/edit_product.html', {'form': form})

@login_required
def buyer_dashboard(request):
    user = request.user

    # Orders summary (use 'user' instead of 'buyer')
    orders_in_progress = Order.objects.filter(user=user, status="Processing").count()
    awaiting_shipment = Order.objects.filter(user=user, status="Shipped").count()
    recent_orders = Order.objects.filter(user=user).order_by("-created_at")[:5]

    # Wishlist count (if your Profile model has wishlist)
    wishlist_count = 0
    if hasattr(user, "profile") and hasattr(user.profile, "wishlist"):
        wishlist_count = user.profile.wishlist.count()

    # Messages count (using Notification model)
    messages_count = Notification.objects.filter(user=user).count()
    recent_messages = Notification.objects.filter(user=user).order_by("-created_at")[:3]

    # Recommended products (latest products)
    recommended_products = Product.objects.order_by("-created_at")[:6]

    context = {
        "orders_in_progress": orders_in_progress,
        "awaiting_shipment": awaiting_shipment,
        "recent_orders": recent_orders,
        "wishlist_count": wishlist_count,
        "messages_count": messages_count,
        "recent_messages": recent_messages,
        "recommended_products": recommended_products,
    }
    return render(request, "marketplace/buyer_dashboard.html", context)


@login_required
def seller_dashboard(request):
    try:
        seller = request.user.seller_profile
    except Seller.DoesNotExist:
        messages.error(request, "You must be a seller to access the dashboard.")
        return redirect("product_list")

    products = seller.products.all()
    orders = Order.objects.filter(items__product__seller=seller).distinct()

    # Metrics
    total_items = products.count()
    total_orders = orders.count()
    total_sold = sum(item.quantity for order in orders for item in order.items.filter(product__seller=seller))
    total_earnings = sum(item.subtotal() for order in orders for item in order.items.filter(product__seller=seller))

    context = {
        "products": products,
        "orders": orders.order_by("-created_at")[:10],
        "total_items": total_items,
        "total_orders": total_orders,
        "total_sold": total_sold,
        "total_earnings": total_earnings,
    }
    return render(request, "marketplace/seller_dashboard.html", context)
def messages(request):
    return render(request, 'marketplace/messages.html')
@login_required
def orders_list(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'marketplace/seller_orders.html', {'orders': orders})
@login_required
def my_products(request):
    if not hasattr(request.user, 'seller_profile'):
        messages.error(request, "You don't have a seller account yet.")
        return redirect('seller_dashboard')

    seller = request.user.seller_profile
    products = Product.objects.filter(seller=seller)
    return render(request, 'marketplace/my_products.html', {'products': products})


@login_required
def account_settings(request):
    return render(request, 'marketplace/account_settings.html')
@login_required
def account_settings(request):
    user = request.user

    if request.method == "POST":
        user.email = request.POST.get("email")
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")
        user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect("account_settings")

    return render(request, "marketplace/account_settings.html")
@login_required
def seller_products(request):
    products = Product.objects.filter(seller=request.user)
    return render(request, "marketplace/seller_products.html", {"products": products})
@login_required
def delete_product(request, pk):
    seller = request.user.seller_profile
    product = get_object_or_404(Product, pk=pk, seller=seller)
    product.delete()
    messages.success(request, f"Product '{product.name}' deleted successfully!")
    return redirect("seller_products")


@login_required
def delete_notification(request, note_id):
    note = get_object_or_404(Notification, pk=note_id, user=request.user)
    note.delete()
    return redirect('seller_dashboard')
# Page for sellers: show only their own products
@login_required
def my_products(request):
    products = Product.objects.filter(seller=request.user)
    return render(request, 'marketplace/my_products.html', {'products': products})

# --- Helper function for notifications ---
def send_order_notifications(order, product, buyer):
    seller = getattr(product, 'seller', None)

    # Notify seller (linked User)
    if seller and hasattr(seller, 'user'):
        Notification.objects.create(
            user=seller.user,
            message=f"New order for {product.name} from {buyer.username}"
        )

    # Notify buyer
    Notification.objects.create(
        user=buyer,
        message=f"Your order for {product.name} has been placed successfully!"
    )

# --- Single product checkout (form-based) ---
@login_required
def checkout_single(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.total = product.price
            order.save()

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=1,
                price=product.price
            )

            send_order_notifications(order, product, request.user)
            messages.success(request, "Order placed successfully!")
            return redirect('order_success', order_id=order.pk)
    else:
        form = CheckoutForm()

    return render(request, 'marketplace/checkout_single.html', {
        'product': product,
        'form': form
    })

# --- Cart checkout (with location + notifications) ---
@login_required
def checkout_cart(request):
    cart_items = CartItem.objects.filter(user=request.user)
    if not cart_items.exists():
        messages.info(request, "Your cart is empty.")
        return redirect("cart_view")

    total = sum(item.product.price * item.quantity for item in cart_items)

    if request.method == "POST":
        lat = request.POST.get("latitude")
        lng = request.POST.get("longitude")

        order = Order.objects.create(
            user=request.user,
            buyer_name=request.user.username,
            buyer_email=request.user.email,
            buyer_address=request.POST.get("buyer_address", "No address provided"),
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
            total=total,
            status="Pending"
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price,
            )
            send_order_notifications(order, item.product, request.user)

        # clear cart
        cart_items.delete()

        messages.success(request, f"Order #{order.pk} placed successfully!")
        return redirect("initiate_payment", order_id=order.pk)

    return render(request, "marketplace/checkout_cart.html", {
        "cart_items": cart_items,
        "total": total,
    })

# --- Cart helpers ---
def _load_cart(request):
    """Load cart from session."""
    return request.session.get('cart', {})

def _save_cart(request, cart):
    """Save cart to session."""
    request.session['cart'] = cart
    request.session.modified = True

def _cart_items(request):
    cart = _load_cart(request)
    cart_items = []
    total = Decimal('0.00')
    bad_ids = []

    for pk_str, quantity in cart.items():
        try:
            pk = int(pk_str)
            product = Product.objects.get(pk=pk)
            subtotal = product.price * int(quantity)
            cart_items.append({
                'product': product,
                'quantity': int(quantity),
                'subtotal': subtotal,
            })
            total += subtotal
        except (ValueError, Product.DoesNotExist, TypeError):
            bad_ids.append(pk_str)

    # Clean up invalid IDs
    if bad_ids:
        for bad_id in bad_ids:
            cart.pop(bad_id, None)
        request.session['cart'] = cart
        request.session.modified = True

    return cart_items, total

@login_required
def update_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, user=request.user)
    if request.method == "POST":
        quantity = int(request.POST.get("quantity", 1))
        cart_item.quantity = quantity
        cart_item.save()
    return redirect("cart_view")

@login_required
def remove_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, user=request.user)
    if request.method == "POST":
        cart_item.delete()
    return redirect("cart_view")

@login_required
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart_item, created = CartItem.objects.get_or_create(
        user=request.user,
        product=product,
        defaults={"quantity": 1}
    )

    if not created:
        cart_item.quantity += 1
        cart_item.save()

    messages.success(request, f"{product.name} added to cart!")  # ✅ Correct usage
    return redirect("cart_view")

@login_required
def cart_view(request):
    cart_items = CartItem.objects.filter(user=request.user)
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render(request, "marketplace/cart.html", {
        "cart_items": cart_items,
        "total": total,
    })

@login_required
def mark_notification_read(request, note_id):
    note = get_object_or_404(Notification, pk=note_id, user=request.user)
    note.is_read = True
    note.save()
    return redirect('seller_dashboard')



@login_required
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)

    # Only allow sellers of the products in the order to update
    if order.items.filter(product__seller=request.user.seller).exists():
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES).keys():
            order.status = new_status
            order.save()
            messages.success(request, f"Order #{order.id} status updated to {new_status}.")
        else:
            messages.error(request, "Invalid status selected.")
    else:
        messages.error(request, "You are not authorized to update this order.")

    return redirect('seller_dashboard')

@login_required
def role_redirect(request):
    if hasattr(request.user, "profile"):
        role = request.user.profile.role
        if role == "seller":
            return redirect("seller_dashboard")
        elif role == "buyer":
            return redirect("buyer_dashboard")
    # fallback
    return redirect("product_list")
@login_required
def seller_orders(request):
    # Only show orders containing products sold by this seller
    orders = Order.objects.filter(items__product__seller__user=request.user).distinct()
    return render(request, "marketplace/seller_orders.html", {"orders": orders})

@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, "marketplace/order_success.html", {"order": order})

@login_required
def mark_order_completed(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.status = "Completed"
    order.save()
    messages.success(request, f"Order #{order.id} marked as completed.")
    return redirect("seller_orders")

@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.status = "Cancelled"
    order.save()
    messages.warning(request, f"Order #{order.id} has been cancelled.")
    return redirect("seller_orders")
def create_order(request):
    # ... your existing order creation logic ...
    order = Order.objects.create(buyer=request.user, total=total)
    # Notify seller
    seller = product.seller.user
    Notification.objects.create(
        user=seller,
        message=f"New order #{order.id} placed for your product."
    )
    # Notify buyer
    Notification.objects.create(
        user=request.user,
        message=f"You placed order #{order.id} successfully."
    )
@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "marketplace/notifications.html", {"notifications": notifications})
