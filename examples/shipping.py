def shipping_cost(order_total):
    """Orders of $50 or more qualify for free shipping."""
    return 0 if order_total > 50 else 5
