"""Company names shown next to ticker symbols, on the dashboard and the trading screen's quote card."""
from helpers import (
    buy,
    client,
    register_and_login,
    use_company_names,
    use_market_prices,
    use_stock_list,
)
from requests.exceptions import ConnectionError as RequestsConnectionError

import market_data


def holder_of_apple(monkeypatch):
    use_market_prices(monkeypatch, {"AAPL": 100.0})
    headers = register_and_login("alice")
    buy(headers, "AAPL", 1)
    return headers


def holding_names(headers):
    return [holding["name"] for holding in client.get("/portfolio", headers=headers).json()["holdings"]]


# ---------- Dashboard (GET /portfolio) ----------

def test_portfolio_shows_each_holdings_company_name(monkeypatch):
    headers = holder_of_apple(monkeypatch)
    use_company_names(monkeypatch, {"AAPL": "Apple Inc. Common Stock"})
    assert holding_names(headers) == ["Apple Inc. Common Stock"]


def test_unknown_company_name_is_blank(monkeypatch):
    headers = holder_of_apple(monkeypatch)
    use_company_names(monkeypatch, {})
    assert holding_names(headers) == [""]


def test_portfolio_still_loads_when_names_cannot_be_fetched(monkeypatch):
    headers = holder_of_apple(monkeypatch)

    def unreachable(symbol):
        raise RequestsConnectionError("no internet")

    monkeypatch.setattr(market_data.trading_client, "get_asset", unreachable)
    assert client.get("/portfolio", headers=headers).status_code == 200


def test_company_name_is_looked_up_only_once(monkeypatch):
    # The dashboard refreshes every 30 seconds; the name must not cost an Alpaca call each time
    headers = holder_of_apple(monkeypatch)
    lookups = use_company_names(monkeypatch, {"AAPL": "Apple Inc. Common Stock"})
    holding_names(headers)
    holding_names(headers)
    assert lookups == ["AAPL"]


def test_failed_lookup_is_tried_again_next_time(monkeypatch):
    headers = holder_of_apple(monkeypatch)

    def unreachable(symbol):
        raise RequestsConnectionError("no internet")

    monkeypatch.setattr(market_data.trading_client, "get_asset", unreachable)
    holding_names(headers)
    use_company_names(monkeypatch, {"AAPL": "Apple Inc. Common Stock"})
    assert holding_names(headers) == ["Apple Inc. Common Stock"]


def test_names_from_the_downloaded_stock_list_need_no_extra_lookup(monkeypatch):
    headers = holder_of_apple(monkeypatch)
    use_stock_list(monkeypatch, [("AAPL", "Apple Inc. Common Stock")])
    client.get("/market/search", params={"q": "apple"}, headers=headers)  # downloads the stock list
    lookups = use_company_names(monkeypatch, {})
    holding_names(headers)
    assert lookups == []


# ---------- Trading screen (GET /market/quote/{symbol}) ----------

def test_quote_shows_the_company_name(monkeypatch):
    headers = holder_of_apple(monkeypatch)
    use_company_names(monkeypatch, {"AAPL": "Apple Inc. Common Stock"})
    assert client.get("/market/quote/AAPL", headers=headers).json()["name"] == "Apple Inc. Common Stock"