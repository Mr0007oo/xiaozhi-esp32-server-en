import random
import httpx
from io import BytesIO
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl
from markitdown import MarkItDown, StreamInfo
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler


TAG = __name__
logger = setup_logging()

CHANNEL_MAP = {
    "V2EX": "v2ex-share",
    "Yes.": "zhihu",
    "Weibo": "weibo",
    "United Morning Paper": "zaobao",
    "Cool Anne.": "coolapk",
    "MKTNews": "mktnews-flash",
    "See you on Wall Street.": "wallstreetcn-quick",
    "36Krypton.": "36kr-quick",
    "Dithering": "douyin",
    "Tiger Po!": "hupu",
    "Let's do it.": "tieba",
    "Today's headlines.": "toutiao",
    "ITHome": "ithome",
    "News.": "thepaper",
    "Satellite news agencies": "sputniknewscn",
    "Reference": "cankaoxiaoxi",
    "Vision Forum": "pcbeta-windows11",
    "Associated Press": "cls-depth",
    "Snowball.": "xueqiu-hotstock",
    "Grunt.": "gelonghui",
    "French money": "fastbull-express",
    "Solidot": "solidot",
    "Hacker News": "hackernews",
    "Product Hunt": "producthunt",
    "Github": "github-trending-today",
    "Beep-beep!": "bilibili-hot-search",
    "Fast hands.": "kuaishou",
    "News.": "kaopu",
    "Kim Xian Data": "jin10",
    "It's hot.": "baidu",
    "Cowboy.": "nowcoder",
    "Minority": "sspai",
    "Precious earth gold": "juejin",
    "Phoenix Network": "ifeng",
    "Bug tribe.": "chongbuluo-latest",
}

# Default news source dictionary, when not specified in configuration
DEFAULT_NEWS_SOURCES = "澎湃新闻;百度热搜;财联社"

DEFAULT_NEWS_API_URL = "https://newsnow.busiyi.world/api/s?id="


def _build_news_api_url(source, configured_url=None):
    """Build the news API URL for a source.

    If the configured URL contains {source}, substitute the encoded source name.
    Otherwise, pass the source as the API's `id` parameter.
    """
    api_url = str(configured_url).strip() if configured_url else DEFAULT_NEWS_API_URL
    if "{source}" in api_url:
        return api_url.replace("{source}", quote(source, safe="")), None
    parts = urlsplit(api_url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["id"] = source
    return (
        urlunsplit((parts.scheme, parts.netloc, parts.path, "", parts.fragment)),
        query,
    )


def _get_newsnow_config(conn):
    # Get from Connection Configuration
    plugins = conn.config.get("plugins", {})
    newsnow = plugins.get("get_news_from_newsnow", {})
    sources = newsnow.get("news_sources", "")
    if isinstance(sources, str) and sources.strip():
        return sources
    if isinstance(sources, (list, tuple)):
        return ";".join(str(item).strip() for item in sources if str(item).strip())

    return ""

def get_news_sources_from_config(conn):
    """Load news sources from the configuration."""
    try:
        result = _get_newsnow_config(conn)
        if result:
            logger.bind(tag=TAG).debug(f"Use configured news sources: {result}")
            return result

        logger.bind(tag=TAG).debug("No information source configuration found, using default configuration")
        return DEFAULT_NEWS_SOURCES

    except Exception as e:
        logger.bind(tag=TAG).error(f"Failed to get source configuration: {e}, Use default configuration")
        return DEFAULT_NEWS_SOURCES


# Example sources returned by get_news_sources_from_config.
example_sources_str = DEFAULT_NEWS_SOURCES.replace(";","、")

GET_NEWS_FROM_NEWSNOW_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "get_news_from_newsnow",
        "description": "Call when user requests to view or listen to news (e.g.'Let's get a story.''What news today?'）.",
        "parameters": {
            "type": "object",
            "properties": {
                "source": {
                    "type": "string",
                    "description": f"Standard Chinese name of source, For example:{example_sources_str}Wait..Optional Parameters, Use default source if not available",
                },
                "detail": {
                    "type": "boolean",
                    "description": "Whether to get details, default tofalse.If fortrue, Get details of the last article.",
                },
                "lang": {
                    "type": "string",
                    "description": "Returns the language used by the usercode, For example:zh_CN/zh_HK/en_US/ja_JPWait, default.zh_CN",
                },
            },
            "required": ["lang"],
        },
    },
}


async def fetch_news_from_api(conn: "ConnectionHandler", source="thepaper"):
    """FromAPIGet NewsList"""
    try:
        news_config = conn.config.get("plugins", {}).get("get_news_from_newsnow", {})
        configured_url = news_config.get("url") if isinstance(news_config, dict) else None
        api_url, request_params = _build_news_api_url(source, configured_url)

        headers = {"User-Agent": "Mozilla/5.0"}
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as client:
            response = await client.get(api_url, params=request_params, headers=headers)

        if response.status_code != 200:
            logger.bind(tag=TAG).error(
                f"Access to informationAPIFailed: HTTP {response.status_code}, source={source}"
            )
            return []
        data = response.json()

        items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items, list):
            logger.bind(tag=TAG).error(f"Access to informationAPIResponse format error: {data}")
            return []
        return [item for item in items if isinstance(item, dict) and item.get("title")]

    except Exception as e:
        logger.bind(tag=TAG).error(f"Access to informationAPIFailed: {e}")
        return []


async def fetch_news_detail(url):
    """Get details of the news page and use itMarkItDownClearHTML"""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as client:
            response = await client.get(url, headers=headers)

        # UseMarkItDownClearHTMLContents
        md = MarkItDown(enable_plugins=False)
        result = md.convert_stream(
            BytesIO(response.content),
            stream_info=StreamInfo(
                mimetype="text/html",
                extension=".html",
                charset=response.encoding or "utf-8",
            ),
        )

        # Get cleaned text content
        clean_text = result.text_content

        # Return hint information if empty after cleanup
        if not clean_text or len(clean_text.strip()) == 0:
            logger.bind(tag=TAG).warning(f"The cleanup is empty.: {url}")
            return "The details of the news could not be deciphered, possibly because of the unique structure of the website or because the content was restricted."

        return clean_text
    except Exception as e:
        logger.bind(tag=TAG).error(f"Failed to get news details: {e}")
        return "Could not close temporary folder: %s"


@register_function(
    "get_news_from_newsnow",
    GET_NEWS_FROM_NEWSNOW_FUNCTION_DESC,
    ToolType.SYSTEM_CTL,
)
async def get_news_from_newsnow(
    conn: "ConnectionHandler",
    source: str = "News.",
    detail: bool = False,
    lang: str = "zh_CN",
):
    """Get the news and choose a random article for broadcasting or get details of the previous one"""
    try:
        # Get the currently configured source
        news_sources = get_news_sources_from_config(conn)

        # IfdetailYesTrue, Get details of the previous article
        detail = str(detail).lower() == "true"
        if detail:
            if (
                not hasattr(conn, "last_newsnow_link")
                or not conn.last_newsnow_link
                or "url" not in conn.last_newsnow_link
            ):
                return ActionResponse(
                    Action.REQLLM,
                    "I'm sorry, I haven't found the latest news. Please get one first.",
                    None,
                )

            url = conn.last_newsnow_link.get("url")
            title = conn.last_newsnow_link.get("title", "Unknown Title")
            source_id = conn.last_newsnow_link.get("source_id", "thepaper")
            source_name = CHANNEL_MAP.get(source_id, "Unknown Source")

            if not url or url == "#":
                return ActionResponse(
                    Action.REQLLM, "Sorry, the news has no available link for details.", None
                )

            logger.bind(tag=TAG).debug(
                f"Access to news details: {title}, Source: {source_name}, URL={url}"
            )

            # Access to news details
            detail_content = await fetch_news_detail(url)

            if not detail_content or detail_content == "Could not close temporary folder: %s":
                return ActionResponse(
                    Action.REQLLM,
                    f"Sorry., Unable to access《{title}》Details, Could be the link is dead or the website structure has changed..",
                    None,
                )

            # Build Details Report
            detail_report = (
                f"Based on the following data:, Use{lang}Responding to user requests for information details: \n\n"
                f"Press title: {title}\n"
                # f"Sources of information: {source_name}\n"
                f"Details: {detail_content}\n\n"
                f"(Summarize the news above in a natural, fluent way for the user. "
                f"Don't mention that it is a summary; tell it as a complete story.)"
            )

            return ActionResponse(Action.REQLLM, detail_report, None)

        # Otherwise, get a newslist and choose one at random
        # Convert Chinese name to EnglishID
        english_source_id = None

        # Check if the Chinese name entered is in the configured news source Medium
        news_sources_list = [name.strip() for name in news_sources.split(";") if name.strip()]
        if source in news_sources_list:
            english_source_id = CHANNEL_MAP.get(source)
        elif not source and news_sources_list:
            source = news_sources_list[0]
            english_source_id = CHANNEL_MAP.get(source)

        # If you can't find the corresponding EnglishID, Use Default Source
        if not english_source_id:
            fallback_source = next(
                (name for name in news_sources_list if CHANNEL_MAP.get(name)),
                "News.",
            )
            logger.bind(tag=TAG).warning(
                f"Invalid source: {source}, Use default source in configuration{fallback_source}"
            )
            english_source_id = CHANNEL_MAP[fallback_source]
            source = fallback_source

        logger.bind(tag=TAG).info(f"Access to information: News sources={source}({english_source_id})")

        # Get NewsList
        news_items = await fetch_news_from_api(conn, english_source_id)

        if not news_items:
            return ActionResponse(
                Action.REQLLM,
                f"Sorry., Could not initialise Bonobo{source}Access to news messages, Please try or try another source later..",
                None,
            )

        # Select a random news item
        selected_news = random.choice(news_items)
        title = selected_news.get("title", "Unknown Title")

        # Saves the current news link to a connected object for subsequent details
        if not hasattr(conn, "last_newsnow_link"):
            conn.last_newsnow_link = {}
        conn.last_newsnow_link = {
            "url": selected_news.get("url", "#"),
            "title": title,
            "source_id": english_source_id,
        }

        # Build news reports
        news_report = (
            f"Based on the following data:, Use{lang}Responding to requests for information from users: \n\n"
            f"Press title: {title}\n"
            # f"Sources of information: {source}\n"
            f"(Please be natural.、It's a free-flowing way to present this newsline to users., "
            f"Reminds users to request details, This is when you get the details of the news..)"
        )

        return ActionResponse(Action.REQLLM, news_report, None)

    except Exception as e:
        logger.bind(tag=TAG).error(f"Error getting news: {e}")
        return ActionResponse(
            Action.REQLLM, "Sorry, there was an error in getting the news. Please try again later.", None
        )
