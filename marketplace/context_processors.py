def cart_count(request):
    cart = request.session.get('cart', {})
    if not isinstance(cart, dict):
        return {'cart_count': 0}
    return {'cart_count': sum(int(quantity) for quantity in cart.values())}
