import yfinance as yf
import math


class StockTracker:

    @staticmethod
    def get_current_price(ticker: str) -> float | None:
        """
        Gibt Preis in EUR zurück.
        Versucht mehrere Methoden falls der Ticker nicht direkt klappt.
        """
        # Methode 1: Direkter Ticker-Abruf
        price, currency = StockTracker._fetch_price_and_currency(ticker)

        # Methode 2: Falls kein Preis → ISIN-Suche versuchen
        if not price and len(ticker) == 12 and ticker[:2].isalpha():
            # Sieht wie ISIN aus → suchen
            alt = StockTracker._search_ticker_for_isin(ticker)
            if alt:
                price, currency = StockTracker._fetch_price_and_currency(alt)

        if not price or price <= 0:
            return None

        # Währung → EUR
        return StockTracker._to_eur(price, currency)

    @staticmethod
    def _fetch_price_and_currency(ticker: str):
        """Gibt (price, currency) zurück oder (None, 'EUR')."""
        price    = None
        currency = "EUR"
        try:
            stock = yf.Ticker(ticker)
            # fast_info versuchen
            try:
                fi  = stock.fast_info
                raw = fi.last_price
                if raw is not None and not math.isnan(float(raw)) and float(raw) > 0:
                    price = float(raw)
                try:
                    currency = (fi.currency or "EUR").upper()
                except Exception:
                    pass
            except Exception:
                pass

            # Fallback: history
            if not price:
                hist = stock.history(period="5d")
                if not hist.empty:
                    price = float(hist["Close"].iloc[-1])
                    try:
                        currency = (stock.info.get("currency") or "EUR").upper()
                    except Exception:
                        pass
        except Exception:
            pass
        return price, currency

    @staticmethod
    def _search_ticker_for_isin(isin: str) -> str | None:
        """Versucht über yfinance.Search den richtigen Ticker zu finden."""
        try:
            results = yf.Search(isin, max_results=5).quotes
            if not results:
                return None
            # Bevorzuge EUR-Ticker (Xetra .DE oder Frankfurt .F)
            for q in results:
                sym = q.get("symbol", "")
                if sym.endswith(".DE") or sym.endswith(".F"):
                    return sym
            # Sonst ersten Treffer
            return results[0].get("symbol")
        except Exception:
            return None

    @staticmethod
    def _to_eur(price: float, currency: str) -> float:
        if currency == "EUR":
            return round(price, 2)
        elif currency == "USD":
            rate = StockTracker._fx_rate("EURUSD=X")
            return round(price * rate, 2)
        elif currency == "GBP":
            rate = StockTracker._fx_rate("EURGBP=X")
            return round(price * rate, 2)
        elif currency == "GBX":  # Britische Pence
            rate = StockTracker._fx_rate("EURGBP=X")
            return round((price / 100.0) * rate, 2)
        else:
            # Unbekannte Währung — Preis unverändert zurückgeben
            return round(price, 2)

    @staticmethod
    def _fx_rate(pair: str) -> float:
        """Gibt 1/rate zurück (also: wie viel EUR pro 1 Fremdwährung)."""
        fallbacks = {"EURUSD=X": 0.92, "EURGBP=X": 1.17}
        try:
            rate = yf.Ticker(pair).fast_info.last_price
            if rate and not math.isnan(float(rate)) and float(rate) > 0:
                return round(1.0 / float(rate), 6)
        except Exception:
            pass
        return fallbacks.get(pair, 1.0)

    @staticmethod
    def get_history(ticker: str, period: str = "1mo") -> list[dict]:
        try:
            hist = yf.Ticker(ticker).history(period=period)
            return [
                {
                    "date":  dt.strftime("%Y-%m-%d %H:%M" if period == "1d" else "%Y-%m-%d"),
                    "close": round(float(row["Close"]), 2)
                }
                for dt, row in hist.iterrows()
            ]
        except Exception:
            return []

    @staticmethod
    def get_performance(ticker: str, buy_price: float, quantity: float) -> dict:
        try:
            cp = StockTracker.get_current_price(ticker)
            if not cp:
                return {}
            invested = buy_price * quantity
            value    = cp * quantity
            pl       = value - invested
            return {
                "current_price": cp,
                "current_value": round(value, 2),
                "invested":      round(invested, 2),
                "pl_euro":       round(pl, 2),
                "pl_percent":    round(pl / invested * 100, 2) if invested else 0,
            }
        except Exception:
            return {}