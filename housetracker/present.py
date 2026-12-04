def format_price(price: float | None) -> str:
    return "?" if price is None else f"{price:,.0f}".replace(",", " ") + " €"
