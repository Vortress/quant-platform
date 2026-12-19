def forward_rate(spot: float, r_dom: float, r_for: float, t: float) -> float:
    """Forward FX por paridad de tipos cubierta (interés simple).

    spot: precio de 1 unidad de la divisa extranjera en divisa doméstica.
    r_dom, r_for: tipos de la divisa doméstica y extranjera (anuales).
    t: plazo en años.
    """
    return spot * (1 + r_dom * t) / (1 + r_for * t)
