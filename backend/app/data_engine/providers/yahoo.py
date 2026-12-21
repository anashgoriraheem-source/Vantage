"""Yahoo Finance chart-API connector (unofficial endpoint, personal/research use).

Verified reaching the endpoint on 2026-12-21 and returning ^NSEI history.
Yahoo terms restrict redistribution: fetched data is stored locally only and
must NOT be committed to the repository. Failures raise ProviderUnavailableError.
"""

from datetime import UTC, date, datetime, tzinfo
from decimal import Decimal
from urllib.parse import quote

import httpx

from app.core.logging import get_logger
from app.data_engine.providers.base import (
    BaseProvider,
    Capability,
    ProviderHealth,
    ProviderInstrumentMeta,
    ProviderUnavailableError,
)
from app.domain.data import PriceRecord

logger = get_logger(__name__)
_USER_AGENT = "VANTAGE-Research/Phase2 (+local research; Python httpx)"


class YahooFinanceProvider(BaseProvider):
    provider_id = "yahoo"
    display_name = "Yahoo Finance (chart API)"
    source_type = "AGGREGATOR"
    priority = 20
    capabilities = frozenset(
        {
            Capability.HISTORICAL_PRICES,
            Capability.INDEX_DATA,
            Capability.INSTRUMENT_METADATA,
        }
    )
    limitations = (
        "Unofficial endpoint; availability/rate limits may change without notice.",
        "Data licence: personal/research use — do not redistribute or commit datasets.",
        "Adjusted close is provider-supplied adjustment, methodology opaque.",
    )

    def __init__(
        self,
        base_url: str = "https://query1.finance.yahoo.com",
        timeout: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._transport = transport

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self._base_url,
            timeout=self._timeout,
            transport=self._transport,
            headers={"User-Agent": _USER_AGENT, "Accept": "application/json"},
        )

    def _chart(self, symbol: str, start: date, end: date, interval: str = "1d") -> dict:
        period1 = int(datetime(start.year, start.month, start.day, tzinfo=UTC).timestamp())
        period2 = int(datetime(end.year, end.month, end.day, tzinfo=UTC).timestamp()) + 86400
        path = f"/v8/finance/chart/{quote(symbol, safe='')}"
        params: dict[str, str | int] = {
            "period1": period1,
            "period2": period2,
            "interval": interval,
            "events": "div,splits",
        }
        try:
            with self._client() as client:
                response = client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(
                self.provider_id, f"network error: {type(exc).__name__}"
            ) from exc
        if response.status_code != 200:
            raise ProviderUnavailableError(
                self.provider_id, f"HTTP {response.status_code} for symbol {symbol}"
            )
        payload = response.json()
        chart = payload.get("chart") or {}
        if chart.get("error"):
            raise ProviderUnavailableError(
                self.provider_id, f"chart error for {symbol}: {chart['error']}"
            )
        results = chart.get("result") or []
        if not results:
            raise ProviderUnavailableError(self.provider_id, f"no chart result for {symbol}")
        return results[0]

    def fetch_historical_daily(
        self, provider_symbol: str, start: date, end: date
    ) -> list[PriceRecord]:
        result = self._chart(provider_symbol, start, end)
        meta = result.get("meta") or {}
        currency = str(meta.get("currency") or "INR")
        tz_name = str(meta.get("exchangeTimezoneName") or "UTC")
        tz: tzinfo = UTC
        try:
            from zoneinfo import ZoneInfo

            tz = ZoneInfo(tz_name)
        except Exception:  # pragma: no cover - exotic tz fallback
            tz = UTC
        timestamps = result.get("timestamp") or []
        quote_block = ((result.get("indicators") or {}).get("quote") or [{}])[0]
        adj_block = ((result.get("indicators") or {}).get("adjclose") or [{}])[0]
        adj_values = adj_block.get("adjclose") or []
        records: list[PriceRecord] = []
        for idx, ts in enumerate(timestamps):

            def _val(key: str, i: int = idx) -> Decimal | None:
                values = quote_block.get(key) or []
                raw = values[i] if i < len(values) else None
                return Decimal(str(raw)) if raw is not None else None

            open_, high, low, close = _val("open"), _val("high"), _val("low"), _val("close")
            if None in (open_, high, low, close):
                continue  # incomplete bar from provider; skip, do not invent
            moment = datetime.fromtimestamp(int(ts), tz=UTC).astimezone(tz)
            volume_raw = (quote_block.get("volume") or [None] * (idx + 1))[idx]
            adj_raw = adj_values[idx] if idx < len(adj_values) else None
            records.append(
                PriceRecord(
                    provider_symbol=provider_symbol,
                    trading_date=moment.date(),
                    timestamp=moment,
                    open=open_,  # type: ignore[arg-type]
                    high=high,  # type: ignore[arg-type]
                    low=low,  # type: ignore[arg-type]
                    close=close,  # type: ignore[arg-type]
                    adj_close=Decimal(str(adj_raw)) if adj_raw is not None else None,
                    volume=int(volume_raw) if volume_raw is not None else None,
                    currency=currency,
                    exchange=str(meta.get("exchangeName") or "") or None,
                )
            )
        records.sort(key=lambda r: r.trading_date)
        return records

    def fetch_instrument_meta(self, provider_symbol: str) -> ProviderInstrumentMeta:
        result = self._chart(provider_symbol, date.today(), date.today())
        meta = result.get("meta") or {}
        return ProviderInstrumentMeta(
            provider_symbol=provider_symbol,
            name=meta.get("longName") or meta.get("shortName"),
            currency=meta.get("currency"),
            instrument_type=meta.get("instrumentType"),
            exchange=meta.get("exchangeName"),
        )

    def health(self) -> ProviderHealth:
        try:
            self._chart("^NSEI", date.today(), date.today())
            return ProviderHealth(self.provider_id, "available", "chart endpoint reachable")
        except ProviderUnavailableError as exc:
            return ProviderHealth(self.provider_id, "unavailable", str(exc))
