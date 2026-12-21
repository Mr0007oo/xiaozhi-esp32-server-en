import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
EMOJI_MAP = {
    "😂": "funny",
    "😭": "crying",
    "😠": "angry",
    "😔": "sad",
    "😍": "loving",
    "😲": "surprised",
    "😱": "shocked",
    "🤔": "thinking",
    "😌": "relaxed",
    "😴": "sleepy",
    "😜": "silly",
    "🙄": "confused",
    "😶": "neutral",
    "🙂": "happy",
    "😆": "laughing",
    "😳": "embarrassed",
    "😉": "winking",
    "😎": "cool",
    "🤤": "delicious",
    "😘": "kissy",
    "😏": "confident",
}
EMOJI_RANGES = [
    (0x1F600, 0x1F64F),
    (0x1F300, 0x1F5FF),
    (0x1F680, 0x1F6FF),
    (0x1F900, 0x1F9FF),
    (0x1FA70, 0x1FAFF),
    (0x2600, 0x26FF),
    (0x2700, 0x27BF),
]


def get_string_no_punctuation_or_emoji(s):
    """Remove spaces, tags and emoticons at the end of a string"""
    chars = list(s)
    # Process opening characters
    start = 0
    while start < len(chars) and is_punctuation_or_emoji(chars[start]):
        start += 1
    # Handle the end characters
    end = len(chars) - 1
    while end >= start and is_punctuation_or_emoji(chars[end]):
        end -= 1
    return "".join(chars[start : end + 1])


def is_punctuation_or_emoji(char):
    """Checks if the characters are spaces, assigns points or emoticons"""
    # Definition of central English points to be removed (including full angles)/Half corner)
    punctuation_set = {
        "，",
        ",",  #Chinese Comma + English Comma
        "。",
        ".",  #Chinese stop + Period
        "！",
        "!",  #Chinese exclamation mark + English exclamation mark
        "“",
        "”",
        '"',  #Chinese Double Quote + Quoted in English
        "：",
        ":",  #Chinese colon + English colon
        "-",
        "－",  #English Hyphen + Chinese full-angle line
        "、",  #Chinesetown.
        "[",
        "]",  #square brackets
        "【",
        "】",  #Chinese square brackets
    }
    if char.isspace() or char in punctuation_set:
        return True
    return is_emoji(char)


async def get_emotion(conn: "ConnectionHandler", text):
    """Detect the emotion expressed in the text."""
    emoji = "🙂"
    emotion = "happy"
    for char in text:
        if char in EMOJI_MAP:
            emoji = char
            emotion = EMOJI_MAP[char]
            break
    try:
        await conn.websocket.send(
            json.dumps(
                {
                    "type": "llm",
                    "text": emoji,
                    "emotion": emotion,
                    "session_id": conn.session_id,
                }
            )
        )
    except Exception as e:
        conn.logger.bind(tag=TAG).warning(f"Failed to send emotional expression, Error:{e}")
    return


def is_emoji(char):
    """Check if the character isemojiEmoticons"""
    code_point = ord(char)
    return any(start <= code_point <= end for start, end in EMOJI_RANGES)


def check_emoji(text):
    """Remove All TextemojiEmoticons"""
    return "".join(char for char in text if not is_emoji(char) and char != "\n")
