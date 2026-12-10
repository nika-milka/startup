import math


def build_forecast(
    c0: float,
    f_cost: float,
    v_cost: float,
    price: float,
    start_clients: int,
    growth: int,
    tax_rate: float = 6.0,
) -> list:
    """Формирует помесячный финансовый прогноз на 12 месяцев с учётом налога."""
    forecast = []
    cumulative = -c0

    for month in range(1, 13):
        clients = start_clients + growth * (month - 1)
        revenue = price * clients
        tax = revenue * (tax_rate / 100.0)
        total_cost = f_cost + v_cost * clients + tax
        profit = revenue - total_cost
        cumulative += profit

        forecast.append({
            "month": month,
            "clients": clients,
            "revenue": round(revenue, 2),
            "tax": round(tax, 2),
            "cost": round(total_cost, 2),
            "profit": round(profit, 2),
            "cumulative": round(cumulative, 2),
        })

    return forecast


def evaluate_startup(
    c0: float,
    f_cost: float,
    v_cost: float,
    price: float,
    start_clients: int,
    growth: int,
    demand: int,
    competition: int,
    tax_rate: float = 6.0,
):
    """Рассчитывает маржу, точку безубыточности, окупаемость и скоринговый балл."""
    net_unit_margin = price * (1.0 - tax_rate / 100.0) - v_cost
    margin_pct = round((net_unit_margin / price) * 100, 1) if price > 0 else 0.0
    forecast = build_forecast(c0, f_cost, v_cost, price, start_clients, growth, tax_rate)

    if net_unit_margin <= 0:
        return 0, None, None, margin_pct, "Критично: отрицательная юнит-экономика", forecast

    n_be = math.ceil(f_cost / net_unit_margin)
    payback_month = next((r["month"] for r in forecast if r["cumulative"] >= 0), None)
    end_clients = forecast[-1]["clients"]
    end_profit = forecast[-1]["profit"]

    score_margin = min(30, int((net_unit_margin / price) * 40))
    score_be = 20 if n_be <= 30 else (12 if n_be <= end_clients else 0)
    score_payback = 20 if (payback_month and payback_month <= 12) else 0
    score_demand = demand * 4
    score_comp = (6 - competition) * 2

    # Ограничение балла при постоянной операционной убыточности на горизонте 12 мес.
    if end_profit <= 0 and payback_month is None:
        total_score = min(35, int(score_margin * 0.3) + score_demand + score_comp)
        status = "Низкий потенциал: постоянная операционная убыточность"
        return total_score, n_be, None, margin_pct, status, forecast

    total_score = score_margin + score_be + score_payback + score_demand + score_comp

    if total_score >= 75:
        status = "Высокий потенциал (проект рекомендуется к запуску)"
    elif total_score >= 50:
        status = "Средний потенциал (требуется доработка экономики)"
    else:
        status = "Низкий потенциал (высокий риск неокупаемости)"

    return total_score, n_be, payback_month, margin_pct, status, forecast