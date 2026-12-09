import math


def build_forecast(c0: float, f_cost: float, v_cost: float, price: float,
                   start_clients: int, growth: int, months: int = 12) -> list:
    rows = []
    cumulative_cashflow = -c0

    for m in range(1, months + 1):
        clients = start_clients + growth * (m - 1)
        revenue = price * clients
        op_cost = f_cost + v_cost * clients
        profit = revenue - op_cost
        cumulative_cashflow += profit

        rows.append({
            "month": m,
            "clients": clients,
            "revenue": round(revenue, 2),
            "cost": round(op_cost, 2),
            "profit": round(profit, 2),
            "cumulative": round(cumulative_cashflow, 2),
        })
    return rows


def evaluate_startup(c0: float, f_cost: float, v_cost: float, price: float,
                     start_clients: int, growth: int, demand: int, competition: int):
    margin = price - v_cost
    forecast = build_forecast(c0, f_cost, v_cost, price, start_clients, growth)

    if margin <= 0:
        return 0, None, None, "Критично: убыточная модель (цена не покрывает переменные затраты)", forecast

    # Операционная точка безубыточности (округление вверх)
    n_be = math.ceil(f_cost / margin)

    # Месяц полной окупаемости (когда накопленный денежный поток >= 0)
    payback_month = None
    for row in forecast:
        if row["cumulative"] >= 0:
            payback_month = row["month"]
            break

    # Скоринг (0–100 баллов)
    score_margin = min(30, int((margin / price) * 40))                    # до 30 баллов
    score_be = 20 if n_be <= 30 else (12 if n_be <= 100 else 5)          # до 20 баллов
    score_payback = 20 if (payback_month and payback_month <= 12) else 5  # до 20 баллов
    score_demand = demand * 4                                            # до 20 баллов
    score_comp = (6 - competition) * 2                                   # до 10 баллов

    total_score = score_margin + score_be + score_payback + score_demand + score_comp

    if total_score >= 75:
        status = "Высокий потенциал (рекомендуется запуск MVP)"
    elif total_score >= 50:
        status = "Средний потенциал (требуется доработка экономики)"
    else:
        status = "Низкий потенциал (высокие риски)"

    return total_score, n_be, payback_month, status, forecast