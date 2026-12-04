from gange.knowledge.providers import KnowledgeProvider


class KnowledgeProviderRegistry:
    def __init__(
            self,
            providers: list[KnowledgeProvider],
    ) -> None:
        self._providers_by_id = {
            provider.provider_id: provider
            for provider in providers
        }

    def get(
            self,
            provider_id: str,
    ) -> KnowledgeProvider | None:
        return self._providers_by_id.get(provider_id)
