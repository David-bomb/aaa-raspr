import abc
import asyncio

import httpx


class ResultsObserver(abc.ABC):
    @abc.abstractmethod
    def observe(self, data: bytes) -> None: ...


async def do_reliable_request(url: str, observer: ResultsObserver) -> None:
    """
    Одна из главных проблем распределённых систем - это ненадёжность связи.

    Ваша задача заключается в том, чтобы таким образом исправить этот код, чтобы он
    умел переживать возвраты ошибок и таймауты со стороны сервера, гарантируя
    успешный запрос (в реальной жизни такая гарантия невозможна, но мы чуть упростим себе задачу).

    Все успешно полученные результаты должны регистрироваться с помощью обсёрвера.
    """

    async with httpx.AsyncClient(timeout=httpx.Timeout(12.0), trust_env=False) as client:
        last_error: Exception | None = None
        for attempt in range(30):
            try:
                response = await client.get(url)
                response.raise_for_status()
                observer.observe(response.content)
                return
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code < 500:
                    raise
                last_error = exc
            except (httpx.RequestError, httpx.TimeoutException) as exc:
                last_error = exc

            await asyncio.sleep(min(0.1 * (2**attempt), 1.0))

    raise RuntimeError("Request did not succeed after retries") from last_error
