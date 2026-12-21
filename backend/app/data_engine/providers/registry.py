"""Provider registry: registration, priority ordering, enabled selection, health."""

from app.core.config import Settings
from app.data_engine.providers.base import (
    BaseProvider,
    ProviderHealth,
    ProviderUnavailableError,
)
from app.data_engine.providers.manual_import import ManualImportProvider
from app.data_engine.providers.official import BseOfficialProvider, NseOfficialProvider
from app.data_engine.providers.yahoo import YahooFinanceProvider


class ProviderNotFoundError(KeyError):
    pass


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, BaseProvider] = {}
        self._enabled: set[str] = set()

    def register(self, provider: BaseProvider, *, enabled: bool = True) -> None:
        self._providers[provider.provider_id] = provider
        if enabled:
            self._enabled.add(provider.provider_id)
        else:
            self._enabled.discard(provider.provider_id)

    def get(self, provider_id: str) -> BaseProvider:
        try:
            return self._providers[provider_id]
        except KeyError as exc:
            raise ProviderNotFoundError(provider_id) from exc

    def is_enabled(self, provider_id: str) -> bool:
        return provider_id in self._enabled and provider_id in self._providers

    def list_all(self) -> list[BaseProvider]:
        return sorted(self._providers.values(), key=lambda p: (p.priority, p.provider_id))

    def enabled_providers(self) -> list[BaseProvider]:
        return [p for p in self.list_all() if p.provider_id in self._enabled]

    def health_report(self) -> list[ProviderHealth]:
        report: list[ProviderHealth] = []
        for provider in self.list_all():
            if provider.provider_id not in self._enabled:
                report.append(
                    ProviderHealth(
                        provider.provider_id,
                        "unavailable",
                        "disabled by configuration (ENABLED_DATA_PROVIDERS)",
                    )
                )
                continue
            report.append(provider.health())
        return report


def build_provider_registry(settings: Settings) -> ProviderRegistry:
    registry = ProviderRegistry()
    enabled = {p.lower() for p in settings.ENABLED_DATA_PROVIDERS}
    registry.register(ManualImportProvider(), enabled="manual_import" in enabled)
    registry.register(
        YahooFinanceProvider(
            base_url=settings.YAHOO_CHART_BASE_URL,
            timeout=settings.PROVIDER_HTTP_TIMEOUT_SECONDS,
        ),
        enabled="yahoo" in enabled,
    )
    # Official connectors are registered for transparency but disabled until
    # an authorised channel exists; health() says exactly why.
    registry.register(NseOfficialProvider(), enabled=False)
    registry.register(BseOfficialProvider(), enabled=False)
    return registry


def require_enabled(registry: ProviderRegistry, provider_id: str) -> BaseProvider:
    provider = registry.get(provider_id)
    if not registry.is_enabled(provider_id):
        raise ProviderUnavailableError(
            provider_id, "provider disabled by configuration (ENABLED_DATA_PROVIDERS)"
        )
    return provider
