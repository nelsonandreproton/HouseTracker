def format_price(price: float | None) -> str:
    return "?" if price is None else f"{price:,.0f}".replace(",", " ") + " €"


def price_attr(price: float | None) -> str:
    """Numeric price for a data attribute. Whole euros stay integers."""
    if price is None:
        return ""
    return str(int(price)) if float(price).is_integer() else str(price)
