from datetime import datetime
import cnlunar
from plugins_func.register import register_function, ToolType, ActionResponse, Action

get_lunar_function_desc = {
    "type": "function",
    "function": {
        "name": "get_lunar",
        "description": (
            "A calendar for specific dates/Information on the calendar and the calendar."
            "Users can specify search content, e.g., calendar date, sky-drying, air-suspension, constellations, eight words, reticence, etc."
            "If no query content is specified, the dry year and calendar date are checked by default."
            "Yes.'What's the calendar today?'、'Today's calendar date'Please use this basic query directly.context, do not call this tool."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Date to query, format asYYYY-MM-DD, For example:2024-01-01.If not provided, use current date",
                },
                "query": {
                    "type": "string",
                    "description": "Queries to search for, e.g., calendar dates, sky-drying, festivals, aerobics, squalids, constellations, eight words, reticence, etc.",
                },
            },
            "required": [],
        },
    },
}


@register_function("get_lunar", get_lunar_function_desc, ToolType.WAIT)
def get_lunar(date=None, query=None):
    """
    To fetch the current calendar/Agricultural calendars, and information on the calendars such as Tianjian, air-conservation, squalor, constellations, eight words, ecstasy
    """
    from core.utils.cache.manager import cache_manager, CacheType

    # If date parameters are provided, use the specified date; otherwise use the current date
    if date:
        try:
            now = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return ActionResponse(
                Action.REQLLM,
                f"Date format error, Please.YYYY-MM-DDFormat, For example:: 2024-01-01",
                None,
            )
    else:
        now = datetime.now()

    current_date = now.strftime("%Y-%m-%d")

    # If query Yes None, Use default text
    if query is None:
        query = "Default query year dry and calendar date"

    # Try to get an agricultural calendar from the cache
    lunar_cache_key = f"lunar_info_{current_date}"
    cached_lunar_info = cache_manager.get(CacheType.LUNAR, lunar_cache_key)
    if cached_lunar_info:
        return ActionResponse(Action.REQLLM, cached_lunar_info, None)

    response_text = f"Responding to queries from users based on the following information, And provide and{query}Relevant information: \n"

    lunar = cnlunar.Lunar(now, godType="8char")
    response_text += (
        "Information on the calendar:\n"
        "%sYear%s%s\n" % (lunar.lunarYearCn, lunar.lunarMonthCn[:-1], lunar.lunarDayCn)
        + "Dry: %sYear %sMonth %sDay\n" % (lunar.year8Char, lunar.month8Char, lunar.day8Char)
        + "It's not good.: belong%s\n" % (lunar.chineseYearZodiac)
        + "Eight words.: %s\n"
        % (
            " ".join(
                [lunar.year8Char, lunar.month8Char, lunar.day8Char, lunar.twohour8Char]
            )
        )
        + "Today's holiday.: %s\n"
        % (
            ",".join(
                filter(
                    None,
                    (
                        lunar.get_legalHolidays(),
                        lunar.get_otherHolidays(),
                        lunar.get_otherLunarHolidays(),
                    ),
                )
            )
        )
        + "Today's vibrancy.: %s\n" % (lunar.todaySolarTerms)
        + "Next breath.: %s %sYear%sMonth%sDay\n"
        % (
            lunar.nextSolarTerm,
            lunar.nextSolarTermYear,
            lunar.nextSolarTermDate[0],
            lunar.nextSolarTermDate[1],
        )
        + "This year's stench.: %s\n"
        % (
            ", ".join(
                [
                    f"{term}({date[0]}Month{date[1]}Day)"
                    for term, date in lunar.thisYearSolarTermsDic.items()
                ]
            )
        )
        + "You've got to be kidding me.: %s\n" % (lunar.chineseZodiacClash)
        + "Constellation: %s\n" % (lunar.starZodiac)
        + "Naeing.: %s\n" % lunar.get_nayin()
        + "Peng Zhu is a bad man.: %s\n" % (lunar.get_pengTaboo(delimit=", "))
        + "Chile: %sPosition.\n" % lunar.get_today12DayOfficer()[0]
        + "The gods.: %s(%s)\n"
        % (lunar.get_today12DayOfficer()[1], lunar.get_today12DayOfficer()[2])
        + "Twenty-eight.: %s\n" % lunar.get_the28Stars()
        + "Where's Yoshigami?: %s\n" % " ".join(lunar.get_luckyGodsDirection())
        + "Today's birth.: %s\n" % lunar.get_fetalGod()
        + "Yes.: %s\n" % "、".join(lunar.goodThing[:10])
        + "Monopoly.: %s\n" % "、".join(lunar.badThing[:10])
        + "(Default return to dry year and calendar date; return to this day only if it is requested to search for taboo information)"
    )

    # Cache the lunar date response.
    cache_manager.set(CacheType.LUNAR, lunar_cache_key, response_text)

    return ActionResponse(Action.REQLLM, response_text, None)
