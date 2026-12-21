import random
import httpx
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler


TAG = __name__
logger = setup_logging()

GET_NEWS_FROM_CHINANEWS_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "get_news_from_chinanews",
        "description": (
            "Call when user requests to view or listen to news (e.g.'Let's get a story.''What news today?'）."
            "Users can specify types of news, such as social, scientific, international, etc."
            "If not, social news is broadcast by default."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Types of information, such as social, scientific and technological, international. Optional parameters, use default categories if not provided",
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


async def fetch_news_from_rss(rss_url):
    """Fetch news from the RSS feed."""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
            response = await client.get(rss_url)

        # ParsingXML
        root = ET.fromstring(response.content)

        # Find AllitemElements (news entry)
        news_items = []
        for item in root.findall(".//item"):
            title = (
                item.find("title").text if item.find("title") is not None else "Untitled"
            )
            link = item.find("link").text if item.find("link") is not None else "#"
            description = (
                item.find("description").text
                if item.find("description") is not None
                else "No description"
            )
            pubDate = (
                item.find("pubDate").text
                if item.find("pubDate") is not None
                else "Unknown Time"
            )

            news_items.append(
                {
                    "title": title,
                    "link": link,
                    "description": description,
                    "pubDate": pubDate,
                }
            )

        return news_items
    except Exception as e:
        logger.bind(tag=TAG).error(f"AccessRSSNews failure: {e}")
        return []


async def fetch_news_detail(url):
    """Access to news page details and summary"""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as client:
            response = await client.get(url)

        soup = BeautifulSoup(response.content, "html.parser")

        # Trying to extract text content (The choicer here needs to be restructured according to the actual website.)
        content_div = soup.select_one(
            ".content_desc, .content, article, .article-content"
        )
        if content_div:
            paragraphs = content_div.find_all("p")
            content = "\n".join(
                [p.get_text().strip() for p in paragraphs if p.get_text().strip()]
            )
            return content
        else:
            # Try to fetch all paragraphs if no specific content area is found
            paragraphs = soup.find_all("p")
            content = "\n".join(
                [p.get_text().strip() for p in paragraphs if p.get_text().strip()]
            )
            return content[:2000]  #Limit Length
    except Exception as e:
        logger.bind(tag=TAG).error(f"Failed to get news details: {e}")
        return "Could not close temporary folder: %s"


def map_category(category_text):
    """Map the Chinese category entered by the user to the category key in the configuration file"""
    if not category_text:
        return None

    # Class map dictionary, currently supporting social, international, financial and economic news, for more types, see profile
    category_map = {
        # Social news
        "Social": "society_rss_url",
        "Social news": "society_rss_url",
        # International Public Information
        "International": "world_rss_url",
        "International Public Information": "world_rss_url",
        # Financial News
        "Finance": "finance_rss_url",
        "Financial News": "finance_rss_url",
        "Finance": "finance_rss_url",
        "Economy": "finance_rss_url",
    }

    # Convert to lowercase and remove spaces
    normalized_category = category_text.lower().strip()

    # Returns map results, returns original input if no matching entry
    return category_map.get(normalized_category, category_text)


@register_function(
    "get_news_from_chinanews",
    GET_NEWS_FROM_CHINANEWS_FUNCTION_DESC,
    ToolType.SYSTEM_CTL,
)
async def get_news_from_chinanews(
    conn: "ConnectionHandler",
    category: str = None,
    detail: bool = False,
    lang: str = "zh_CN",
):
    """Get the news and choose a random article for broadcasting or get details of the previous one"""
    try:
        # IfdetailYesTrue, Get details of the previous article
        if detail:
            if (
                not hasattr(conn, "last_news_link")
                or not conn.last_news_link
                or "link" not in conn.last_news_link
            ):
                return ActionResponse(
                    Action.REQLLM,
                    "I'm sorry, I haven't found the latest news. Please get one first.",
                    None,
                )

            link = conn.last_news_link.get("link")
            title = conn.last_news_link.get("title", "Unknown Title")

            if link == "#":
                return ActionResponse(
                    Action.REQLLM, "Sorry, the news has no available link for details.", None
                )

            logger.bind(tag=TAG).debug(f"Access to news details: {title}, URL={link}")

            # Access to news details
            detail_content = await fetch_news_detail(link)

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
                f"Details: {detail_content}\n\n"
                f"(Summarize the news above in a natural, fluent way for the user. "
                f"Don't mention that it is a summary; tell it as a complete story.)"
            )

            return ActionResponse(Action.REQLLM, detail_report, None)

        # Otherwise, get a newslist and choose one at random
        # Get from ConfigurationRSS URL
        rss_config = conn.config.get("plugins", {}).get("get_news_from_chinanews", {})
        default_rss_url = rss_config.get(
            "default_rss_url", "https://www.chinanews.com.cn/rss/society.xml"
        )

        # Map categories entered by the user to the category key in the configuration
        mapped_category = map_category(category)

        # If categories are provided, try to get matching from the configurationURL
        rss_url = default_rss_url
        if mapped_category and mapped_category in rss_config:
            rss_url = rss_config[mapped_category]

        logger.bind(tag=TAG).info(
            f"Access to information: Original category={category}, Map Category={mapped_category}, URL={rss_url}"
        )

        # Get NewsList
        news_items = await fetch_news_from_rss(rss_url)

        if not news_items:
            return ActionResponse(
                Action.REQLLM, "Please try again later.", None
            )

        # Select a random news item
        selected_news = random.choice(news_items)

        # Saves the current news link to a connected object for subsequent details
        if not hasattr(conn, "last_news_link"):
            conn.last_news_link = {}
        conn.last_news_link = {
            "link": selected_news.get("link", "#"),
            "title": selected_news.get("title", "Unknown Title"),
        }

        # Build news reports
        news_report = (
            f"Based on the following data:, Use{lang}Responding to requests for information from users: \n\n"
            f"Press title: {selected_news['title']}\n"
            f"Release time: {selected_news['pubDate']}\n"
            f"Public information content: {selected_news['description']}\n"
            f"(Please be natural.、It's a free-flowing way to deliver this news to the users., What can be properly summarized, "
            f"Just read the news., I don't need anything extra.."
            f"If the user asks for more details, Tell the users that you can say'Please describe the news in detail.'Get More Content)"
        )

        return ActionResponse(Action.REQLLM, news_report, None)

    except Exception as e:
        logger.bind(tag=TAG).error(f"Error getting news: {e}")
        return ActionResponse(
            Action.REQLLM, "Sorry, there was an error in getting the news. Please try again later.", None
        )
