import httpx
from config.logger import setup_logging
from plugins_func.register import (
    register_function,
    ToolType,
    ActionResponse,
    Action,
)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

_DEFAULT_DESCRIPTION = (
    "Web search tool. This tool is used when users have a clear need to network when searching."
)

WEB_SEARCH_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": _DEFAULT_DESCRIPTION,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search for keywords or questions",
                }
            },
            "required": ["query"],
        },
    },
}


async def _search_metaso(api_key: str, query: str, max_results: int) -> str:
    """Call Pit SearchAPI"""
    url = "https://metaso.cn/api/v1/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "q": query,
        "size": max_results,
        "stream": False,
        "scope": "webpage",
        "includeSummary": True,
        "includeRawContent": False,
        "conciseSnippet": False,
    }
    logger.bind(tag=TAG).debug(f"Pyramid Search Request | URL: {url} | payload: {payload}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.post(url, json=payload, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"Secret Tower Search Response | status: {response.status_code}")

    webpages = data.get("webpages", [])
    if not webpages:
        return "No search results found."

    lines = ["【Online search results"]
    for i, item in enumerate(webpages, 1):
        title = item.get("title", "Untitled")
        snippet = item.get("summary", "")
        date = item.get("date", "")
        lines.append(f"{i}. Title: {title}")
        if date:
            lines.append(f"   Date: {date}")
        if snippet:
            lines.append(f"   Summary: {snippet}")

    return "\n".join(lines)


async def _search_tavily(api_key: str, query: str, max_results: int) -> str:
    """CallTavilySearchAPI"""
    url = "https://api.tavily.com/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "query": query,
        "max_results": max_results,
        "search_depth": "advanced",
        "include_answer": "advanced",
    }
    logger.bind(tag=TAG).debug(f"TavilySearch Request | URL: {url} | payload: {payload}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.post(url, json=payload, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"TavilySearch Response | status: {response.status_code} | data: {data}")

    results = data.get("results", [])
    if not results:
        return "No search results found."

    answer = data.get("answer", "")
    lines = [f"【Online search results】\nSummary: {answer}"]
    # for i, item in enumerate(results, 1):
    # title = item.get("title", "Untitled")
    # summary = item.get("content", "")
    # lines.append(f"{i}. Title:{title}")
    # if summary:
    # lines.append(f"   Summary:{summary}")

    return "\n".join(lines)


async def _search_serply(api_key: str, query: str, max_results: int) -> str:
    """CallSerplySearchAPI"""
    url = "https://api.serply.io/v1/search"
    headers = {
        "X-Api-Key": api_key,
        "User-Agent": "xiaozhi-esp32-server",
    }
    # SerplyOne page tops10Article, with a possible return of slightly morenum, We need a local cut.
    params = {"q": query, "num": min(max_results, 10)}
    logger.bind(tag=TAG).debug(f"SerplySearch Request | URL: {url} | params: {params}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.get(url, params=params, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"SerplySearch Response | status: {response.status_code}")

    if response.status_code != 200:
        detail = data.get("detail", "") if isinstance(data, dict) else ""
        logger.bind(tag=TAG).error(
            f"SerplySearch Failed | status: {response.status_code} | detail: {detail}"
        )
        return "Network search request failed, checkAPI KeyCorrect."

    results = data.get("results", [])
    if not results:
        return "No search results found."

    lines = ["【Online search results"]
    for i, item in enumerate(results[:max_results], 1):
        title = item.get("title", "Untitled")
        snippet = item.get("description", "")
        lines.append(f"{i}. Title: {title}")
        if snippet:
            lines.append(f"   Summary: {snippet}")

    return "\n".join(lines)


async def _search_outcrawl(api_key: str, query: str, max_results: int) -> str:
    """CallOutcrawlSearchAPI"""
    url = "https://api.outcrawl.ai/v1/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "xiaozhi-esp32-server",
    }
    # OutcrawlUp to one return20Article
    payload = {"query": query, "limit": max(1, min(max_results, 20))}
    logger.bind(tag=TAG).debug(f"OutcrawlSearch Request | URL: {url} | payload: {payload}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.post(url, json=payload, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"OutcrawlSearch Response | status: {response.status_code}")

    if response.status_code != 200:
        # The error envelope is {"code": "...", "message": "...", "details": {}}.
        # The code is selected from the service's documented set of values.
        code = data.get("code", "") if isinstance(data, dict) else ""
        detail = data.get("message", "") if isinstance(data, dict) else ""
        logger.bind(tag=TAG).error(
            f"OutcrawlSearch Failed | status: {response.status_code} | code: {code} | detail: {detail}"
        )
        if code == "quota_exceeded":
            # ThecodeCovers both situations: requested maximum flow per minute, or monthlycreditsExhaustion
            return "The network search is restricted or the amount is exhausted, please try again or check laterOutcrawlaccount balance."
        if code == "unauthorized":
            return "Network search request failed, checkAPI KeyCorrect."
        # Othercode（bad_request、no_capacity、search_refused、internalWait
        # Mostly for input problems or temporary service-end malfunctions, lead to retry
        return "The online search request failed, please try again later."

    hits = data.get("hits", [])
    if not hits:
        return "No search results found."

    lines = ["【Online search results"]
    for i, item in enumerate(hits[:max_results], 1):
        title = item.get("title") or "Untitled"
        snippet = item.get("snippet", "")
        lines.append(f"{i}. Title: {title}")
        if snippet:
            lines.append(f"   Summary: {snippet}")

    return "\n".join(lines)


async def _search_specstream(api_key: str, query: str, max_results: int) -> str:
    """CallSpecStreamSearchAPI"""
    url = "https://api.specstream.ai/v1/web-search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "xiaozhi-esp32-server",
    }
    # Single10It's at the base price, so...numPress1Present.10Intercept
    params = {"q": query, "num": max(1, min(max_results, 10))}
    logger.bind(tag=TAG).debug(f"SpecStreamSearch Request | URL: {url} | params: {params}")
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0)) as client:
        response = await client.get(url, params=params, headers=headers)
    data = response.json()
    logger.bind(tag=TAG).debug(f"SpecStreamSearch Response | status: {response.status_code}")

    if response.status_code != 200:
        # Error Envelope As {"error": {"code": "...", "message": "...", "details": {}}}
        error = data.get("error", {}) if isinstance(data, dict) else {}
        code = error.get("code", "") if isinstance(error, dict) else ""
        detail = error.get("message", "") if isinstance(error, dict) else ""
        logger.bind(tag=TAG).error(
            f"SpecStreamSearch Failed | status: {response.status_code} | code: {code} | detail: {detail}"
        )
        if code in ("missing_api_key", "invalid_token"):
            return "Network search request failed, checkAPI KeyCorrect."
        if code in ("insufficient_balance", "payment_required"):
            return "We've run out of online search lines. Check it out.SpecStreamaccount balance."
        # Othercode（rate_limited、capacity、bad_request) Unanimously guide the retest
        return "The online search request failed, please try again later."

    page = data.get("data") or {}
    sources = page.get("sources", [])
    if not sources:
        return "No search results found."

    lines = ["【Online search results"]
    answer = (page.get("answer") or {}).get("value", "")
    if answer:
        lines.append(f"Summary: {answer}")
    for i, item in enumerate(sources[:max_results], 1):
        title = item.get("title") or "Untitled"
        snippet = item.get("snippet", "")
        date = item.get("published") or ""
        lines.append(f"{i}. Title: {title}")
        if date:
            lines.append(f"   Date: {date}")
        if snippet:
            lines.append(f"   Summary: {snippet}")

    return "\n".join(lines)


@register_function("web_search", WEB_SEARCH_FUNCTION_DESC, ToolType.SYSTEM_CTL)
async def web_search(conn: "ConnectionHandler", query: str = None):
    logger.bind(tag=TAG).info(f"web_search Called | query={query}")
    if not query:
        return ActionResponse(Action.REQLLM, "Please provide search keywords.", None)

    web_search_config = conn.config.get("plugins", {}).get("web_search", {})
    provider = web_search_config.get("provider", "").lower()
    max_results = int(web_search_config.get("max_results", 3))
    logger.bind(tag=TAG).info(f"web_search Configure | provider={provider} | max_results={max_results} | config_keys={list(web_search_config.keys())}")

    api_key = web_search_config.get("api_key", "")
    if not api_key:
        return ActionResponse(
            Action.REQLLM,
            "Web search API key is not configured. Please add it to the configuration file.",
            None,
        )

    try:
        if provider == "metaso":
            result_text = await _search_metaso(api_key, query, max_results)
        elif provider == "tavily":
            result_text = await _search_tavily(api_key, query, max_results)
        elif provider == "serply":
            result_text = await _search_serply(api_key, query, max_results)
        elif provider == "outcrawl":
            result_text = await _search_outcrawl(api_key, query, max_results)
        elif provider == "specstream":
            result_text = await _search_specstream(api_key, query, max_results)
        else:
            return ActionResponse(
                Action.REQLLM,
                f"Unconfigured or configured search source for network search is invalid（Current: {provider}）, Please check configuration.",
                None,
            )
        logger.bind(tag=TAG).info(f"Search result assembly complete:\n{result_text}")
    except httpx.TimeoutException:
        logger.bind(tag=TAG).error("Online search request timed out")
        result_text = "The online search request is timed out, please try again later."
    except httpx.HTTPStatusError as e:
        logger.bind(tag=TAG).error(f"Network search request failed: {e}")
        result_text = "The online search request failed, please try again later."
    except Exception as e:
        logger.bind(tag=TAG).error(f"Network search anomaly: {e}")
        result_text = "The network search has an anomaly, so please try again later."

    return ActionResponse(Action.REQLLM, result_text, None)
