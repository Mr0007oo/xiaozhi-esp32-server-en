import asyncio
import httpx
from bs4 import BeautifulSoup
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from core.utils.util import get_ip_info
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

GET_WEATHER_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": (
            "For a given location, the user should provide a location such as Hangzhou Weather, the parameter being Hangzhou."
            "If the user is referring to the province, the default is for the capital city. If the user is not referring to the province or city but to a place name, the provincial capital city of the province in which it is located is used by default."
            "Important: Local Future7The weather is already available in the context and users will never call this tool if they do not identify other cities."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "Location name, for example, Hangzhou. Optional parameters, if not provided, not passed",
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

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36"
    )
}

# Weather Code https://dev.qweather.com/docs/resource/icons/#weather-icons
WEATHER_CODE_MAP = {
    "100": "Clear",
    "101": "Cloudy",
    "102": "Cloudy.",
    "103": "It's cloudy.",
    "104": "Vagina",
    "150": "Clear",
    "151": "Cloudy",
    "152": "Cloudy.",
    "153": "It's cloudy.",
    "300": "Rain shower",
    "301": "Strong showers.",
    "302": "Thunder showers",
    "303": "Thunder showers.",
    "304": "There's hail in the rain.",
    "305": "Ame!",
    "306": "Rain",
    "307": "Rain",
    "308": "Extreme rainfall",
    "309": "Puffy rain/Rain",
    "310": "Heavy rain",
    "311": "Big rain.",
    "312": "It's a storm.",
    "313": "Frozen rain",
    "314": "Small enough to rain.",
    "315": "Into the rain.",
    "316": "Big enough to rain.",
    "317": "It's a storm.",
    "318": "It's a big storm.",
    "350": "Rain shower",
    "351": "Strong showers.",
    "399": "Rain",
    "400": "Yuki.",
    "401": "Snow.",
    "402": "Snow.",
    "403": "Snow.",
    "404": "Rain and snow.",
    "405": "Rain and snow",
    "406": "A shower with snow",
    "407": "Snowstack",
    "408": "Small enough to snow.",
    "409": "Into the snow.",
    "410": "Big enough to be snowy.",
    "456": "A shower with snow",
    "457": "Snowstack",
    "499": "Snow",
    "500": "Mist",
    "501": "Mist",
    "502": "Smog",
    "503": "Janshah.",
    "504": "Dust.",
    "507": "Sandstorm",
    "508": "Sandstorm.",
    "509": "Fog.",
    "510": "Fog.",
    "511": "Medium haze",
    "512": "Heavy haze",
    "513": "Serious haze.",
    "514": "Mist.",
    "515": "A very strong fog.",
    "900": "Hot",
    "901": "Cold",
    "999": "Unknown",
}


async def fetch_city_info(location, api_key, api_host):
    url = f"https://{api_host}/geo/v2/city/lookup"
    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
        response = await client.get(
            url,
            params={
                "key": api_key,
                "location": location,
                "lang": "zh",
                "number": 1,
            },
            headers=HEADERS,
        )
    try:
        data = response.json()
    except ValueError:
        logger.bind(tag=TAG).error(
            f"Failed to get weather cities: HTTP {response.status_code} Back to Africa JSON Contents"
        )
        return None
    if not isinstance(data, dict):
        logger.bind(tag=TAG).error("Access to weather cities failed: no response JSON Object")
        return None
    if response.status_code != 200 or data.get("code") != "200":
        logger.bind(tag=TAG).error(
            f"Failed to get weather cities: HTTP {response.status_code}, Code {data.get('code')}"
        )
        return None
    return data.get("location", [])[0] if data.get("location") else None


async def fetch_weather_data(city_info, api_key, api_host):
    location_id = city_info.get("id")
    if not location_id:
        return None

    base_url = f"https://{api_host}/v7/weather"
    params = {"key": api_key, "location": location_id, "lang": "zh"}

    async def request(client, endpoint):
        response = await client.get(f"{base_url}/{endpoint}", params=params, headers=HEADERS)
        try:
            data = response.json()
        except ValueError:
            return None
        if response.status_code != 200 or data.get("code") != "200":
            logger.bind(tag=TAG).error(
                f"Failed to get weather data: Interface={endpoint} HTTP {response.status_code}, Code {data.get('code')}"
            )
            return None
        return data

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as client:
            now, daily = await asyncio.gather(
                request(client, "now"), request(client, "7d")
            )
    except Exception as e:
        logger.bind(tag=TAG).warning(f"Get weather JSON Interface failed, The web interface will be tried: {e}")
        return None
    if now is None or daily is None:
        return None
    return now, daily


def build_weather_report(city_info, now_data, daily_data):
    city_name = city_info.get("name") or city_info.get("adm2") or "Unknown location"
    now = now_data.get("now", {})
    weather_report = f"What is your location?: {city_name}\n\n"
    weather_report += f"Current weather: {now.get('text', 'Unknown')}\n"

    current_basic = {
        "Temperature": f"{now['temp']}℃" if now.get("temp") is not None else None,
        "Body temperature": f"{now['feelsLike']}℃" if now.get("feelsLike") is not None else None,
        "Humidity": f"{now['humidity']}%" if now.get("humidity") is not None else None,
        "Wind direction": now.get("windDir"),
        "Wind": now.get("windScale"),
        "Visibility": f"{now['vis']}Perigee" if now.get("vis") is not None else None,
        "Pressure": f"{now['pressure']}hPa" if now.get("pressure") is not None else None,
        "Precipitation": f"{now['precip']}mm" if now.get("precip") is not None else None,
    }
    current_basic = {key: value for key, value in current_basic.items() if value}
    if current_basic:
        weather_report += "Detailed parameters:\n"
        weather_report += "".join(f"  · {key}: {value}\n" for key, value in current_basic.items())

    weather_report += "\nFuture7Day forecast:\n"
    for item in daily_data.get("daily", [])[:7]:
        date = item.get("fxDate", "Unknown date")
        weather = item.get("textDay") or WEATHER_CODE_MAP.get(item.get("iconDay"), "Unknown")
        high = item.get("tempMax", "Unknown")
        low = item.get("tempMin", "Unknown")
        weather_report += f"{date}: {weather}, Temperature {low}~{high}℃\n"
    weather_report += "\n（If you need specific weather, please tell me the date."
    return weather_report


async def fetch_weather_page(url):
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(10.0, connect=3.0), follow_redirects=True
    ) as client:
        response = await client.get(url, headers=HEADERS)
    return BeautifulSoup(response.text, "html.parser") if response.status_code == 200 else None


def parse_weather_info(soup):
    city_name = soup.select_one("h1.c-submenu__location").get_text(strip=True)

    current_abstract = soup.select_one(".c-city-weather-current .current-abstract")
    current_abstract = (
        current_abstract.get_text(strip=True) if current_abstract else "Unknown"
    )

    current_basic = {}
    for item in soup.select(
        ".c-city-weather-current .current-basic .current-basic___item"
    ):
        parts = item.get_text(strip=True, separator=" ").split(" ")
        if len(parts) == 2:
            key, value = parts[1], parts[0]
            current_basic[key] = value

    temps_list = []
    for row in soup.select(".city-forecast-tabs__row")[:7]:  #Before7Day data
        date = row.select_one(".date-bg .date").get_text(strip=True)
        weather_code = (
            row.select_one(".date-bg .icon")["src"].split("/")[-1].split(".")[0]
        )
        weather = WEATHER_CODE_MAP.get(weather_code, "Unknown")
        temps = [span.get_text(strip=True) for span in row.select(".tmp-cont .temp")]
        high_temp, low_temp = (temps[0], temps[-1]) if len(temps) >= 2 else (None, None)
        temps_list.append((date, weather, high_temp, low_temp))

    return city_name, current_abstract, current_basic, temps_list


@register_function("get_weather", GET_WEATHER_FUNCTION_DESC, ToolType.SYSTEM_CTL)
async def get_weather(conn: "ConnectionHandler", location: str = None, lang: str = "zh_CN"):
    from core.utils.cache.manager import cache_manager, CacheType

    weather_config = conn.config.get("plugins", {}).get("get_weather", {})
    api_host = weather_config.get("api_host", "mj7p3y7naa.re.qweatherapi.com")
    api_key = weather_config.get("api_key", "a861d0d5e7bf4ee1a83d9a9e4f96d4da")
    default_location = weather_config.get("default_location", "广州")
    client_ip = conn.client_ip

    # Priority use of user-providedlocationParameters
    if not location:
        # Through ClientIPParsing the city
        if client_ip:
            # Get first from the cacheIPCorresponding City Information
            cached_ip_info = cache_manager.get(CacheType.IP_INFO, client_ip)
            if cached_ip_info:
                location = cached_ip_info.get("city")
            else:
                # Cache Pending, CallAPIAccess
                # get_ip_info Synchronization requests Call, place the thread pool to avoid jamming the main event cycle
                ip_info = await asyncio.to_thread(get_ip_info, client_ip, logger)
                if ip_info:
                    cache_manager.set(CacheType.IP_INFO, client_ip, ip_info)
                    location = ip_info.get("city")

            if not location:
                location = default_location
        else:
            # If notIP, Use default position
            location = default_location
    # Try to get full weather report from the cache
    weather_cache_key = f"full_weather_{location}_{lang}"
    cached_weather_report = cache_manager.get(CacheType.WEATHER, weather_cache_key)
    if cached_weather_report:
        return ActionResponse(Action.REQLLM, cached_weather_report, None)

    # Cache uncut, get real-time weather data
    city_info = await fetch_city_info(location, api_key, api_host)
    if not city_info:
        return ActionResponse(
            Action.REQLLM,
            f"Not yet. {location} The weather.（Urban not found or weather service not available）, Please try again later.",
            None,
        )
    weather_data = await fetch_weather_data(city_info, api_key, api_host)
    if weather_data:
        weather_report = build_weather_report(city_info, *weather_data)
    else:
        fx_link = city_info.get("fxLink")
        soup = await fetch_weather_page(fx_link) if fx_link else None
        if not soup:
            return ActionResponse(Action.REQLLM, None, "Failed to request weather data")
        city_name, current_abstract, current_basic, temps_list = parse_weather_info(soup)
        weather_report = f"What is your location?: {city_name}\n\nCurrent weather: {current_abstract}\n"
        if current_basic:
            weather_report += "Detailed parameters:\n"
            weather_report += "".join(
                f"  · {key}: {value}\n" for key, value in current_basic.items() if value != "0"
            )
        weather_report += "\nFuture7Day forecast:\n"
        weather_report += "".join(
            f"{date}: {weather}, Temperature {low}~{high}\n"
            for date, weather, high, low in temps_list
        )
        weather_report += "\n（If you need specific weather, please tell me the date."

    # Cache full weather report
    cache_manager.set(CacheType.WEATHER, weather_cache_key, weather_report)

    return ActionResponse(Action.REQLLM, weather_report, None)
