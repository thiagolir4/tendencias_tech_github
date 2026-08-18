"""Cliente para a GitHub Search API com paginação e controle de rate limit.

Ver docs/01-extracao-bronze.md (Conceitos 1-4) para a explicação de por que cada
parte deste código existe.
"""
from __future__ import annotations

import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

GITHUB_API_URL = "https://api.github.com"
SEARCH_REPOSITORIES_ENDPOINT = f"{GITHUB_API_URL}/search/repositories"

MAX_RESULTS_PER_QUERY = 1000  # teto fixo da Search API -- não dá pra paginar além disso
PER_PAGE = 100  # máximo permitido por página pela API


class GitHubSearchClient:
    def __init__(self, token: str, per_page: int = PER_PAGE) -> None:
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        self._per_page = per_page

    def search_repositories(
        self,
        query: str,
        sort: str = "stars",
        order: str = "desc",
        max_results: int = MAX_RESULTS_PER_QUERY,
    ) -> list[dict[str, Any]]:
        max_results = min(max_results, MAX_RESULTS_PER_QUERY)
        results: list[dict[str, Any]] = []
        page = 1

        while len(results) < max_results:
            payload = self._get_with_backoff(
                SEARCH_REPOSITORIES_ENDPOINT,
                params={
                    "q": query,
                    "sort": sort,
                    "order": order,
                    "per_page": self._per_page,
                    "page": page,
                },
            )
            items = payload.get("items", [])
            if not items:
                break

            results.extend(items)

            if len(items) < self._per_page:
                break  # página veio incompleta -> não tem próxima

            page += 1

        return results[:max_results]

    def _get_with_backoff(
        self, url: str, params: dict[str, Any], max_retries: int = 5
    ) -> dict[str, Any]:
        for attempt in range(1, max_retries + 1):
            response = self._session.get(url, params=params, timeout=30)

            if response.status_code == 200:
                self._respect_rate_limit(response)
                return response.json()

            if response.status_code in (403, 429):
                wait_seconds = self._seconds_until_retry(response)
                logger.warning(
                    "Rate limit atingido (status %s). Esperando %.0fs "
                    "(tentativa %d/%d).",
                    response.status_code,
                    wait_seconds,
                    attempt,
                    max_retries,
                )
                time.sleep(wait_seconds)
                continue

            if response.status_code >= 500:
                wait_seconds = 2**attempt  # backoff exponencial: 2s, 4s, 8s...
                logger.warning(
                    "Erro %s do lado do GitHub. Tentando de novo em %ds.",
                    response.status_code,
                    wait_seconds,
                )
                time.sleep(wait_seconds)
                continue

            response.raise_for_status()

        raise RuntimeError(f"Falhou após {max_retries} tentativas: {url} params={params}")

    @staticmethod
    def _respect_rate_limit(response: requests.Response) -> None:
        remaining = int(response.headers.get("X-RateLimit-Remaining", 1))
        if remaining > 0:
            return

        reset_at = int(response.headers.get("X-RateLimit-Reset", time.time()))
        wait_seconds = max(reset_at - time.time(), 0) + 1
        logger.info("Cota zerada. Esperando %.0fs até o reset.", wait_seconds)
        time.sleep(wait_seconds)

    @staticmethod
    def _seconds_until_retry(response: requests.Response) -> float:
        retry_after = response.headers.get("Retry-After")
        if retry_after is not None:
            return float(retry_after)

        reset_at = response.headers.get("X-RateLimit-Reset")
        if reset_at is not None:
            return max(float(reset_at) - time.time(), 1.0)

        return 60.0  # sem header nenhum pra guiar -- espera um valor conservador
