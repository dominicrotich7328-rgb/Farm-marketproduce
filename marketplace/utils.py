from decimal import Decimal
from .models import Product

def _load_cart(request):
    return request.session.get('cart', {})

def _save_cart(request, cart):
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
            subtotal = product.price * quantity
            cart_items.append({
                'product': product,
                'quantity': int(quantity),
                'subtotal': subtotal,
            })
            total += subtotal
        except (ValueError, Product.DoesNotExist, TypeError):
            bad_ids.append(pk_str)

    if bad_ids:
        for bad_id in bad_ids:
            cart.pop(bad_id, None)
        request.session['cart'] = cart
        request.session.modified = True

    return cart_items, total
