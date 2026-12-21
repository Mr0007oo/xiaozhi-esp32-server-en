"""ASR provider Common tool: construction period stdout Grab, grab.FunASR Result resolution."""

import io
import re
import sys
import threading

from config.logger import setup_logging

TAG = __name__
logger = setup_logging()

# sys.stdout It's a process-level global, and the SPX will cover each other; distributed on a linear basis
_STDOUT_STATE_LOCK = threading.Lock()
_THREAD_CAPTURE = threading.local()
_STDOUT_PROXY = None
_STDOUT_REAL = None
_CAPTURE_DEPTH = 0


class _ThreadRoutedStdout:
    def __init__(self, real):
        self._real = real

    def write(self, text):
        stack = getattr(_THREAD_CAPTURE, "stack", None)
        if not stack:
            return self._real.write(text)
        for buffer in stack:  #The outer layer also depends on the output of the inner layer.
            buffer.write(text)
        return len(text)

    def flush(self):
        return self._real.flush()

    def __getattr__(self, name):
        return getattr(self._real, name)


class CaptureOutput:
    """Capture Build Period stdout（C Library Direct print）; tag is a log tag."""

    def __init__(self, tag: str = TAG):
        self._tag = tag
        self.output = ""

    def __enter__(self):
        global _STDOUT_PROXY, _STDOUT_REAL, _CAPTURE_DEPTH
        with _STDOUT_STATE_LOCK:
            if _STDOUT_PROXY is None:
                _STDOUT_REAL = sys.stdout
                _STDOUT_PROXY = _ThreadRoutedStdout(_STDOUT_REAL)
                sys.stdout = _STDOUT_PROXY
            _CAPTURE_DEPTH += 1
        stack = getattr(_THREAD_CAPTURE, "stack", None)
        if stack is None:
            stack = _THREAD_CAPTURE.stack = []
        self._buffer = io.StringIO()
        stack.append(self._buffer)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        global _STDOUT_PROXY, _STDOUT_REAL, _CAPTURE_DEPTH
        stack = getattr(_THREAD_CAPTURE, "stack", [])
        if stack and stack[-1] is self._buffer:
            stack.pop()
        with _STDOUT_STATE_LOCK:
            _CAPTURE_DEPTH -= 1
            if _CAPTURE_DEPTH <= 0 and _STDOUT_PROXY is not None:
                # Only self-assessed agents were restored and replaced elsewhere during the period.
                if sys.stdout is _STDOUT_PROXY:
                    sys.stdout = _STDOUT_REAL
                _STDOUT_PROXY = None
                _STDOUT_REAL = None
        self.output = self._buffer.getvalue()
        self._buffer.close()
        if self.output:
            logger.bind(tag=self._tag).info(self.output.strip())


EMOTION_EMOJI_MAP = {
    "HAPPY": "🙂",
    "SAD": "😔",
    "ANGRY": "😡",
    "NEUTRAL": "😶",
    "FEARFUL": "😰",
    "DISGUSTED": "🤢",
    "SURPRISED": "😲",
    "EMO_UNKNOWN": "😶",  #Unknown emotion default neutral expression
}
# EVENT_EMOJI_MAP = {
#"<|BGM|>": "🎼",
#"<|Speech|>": "",
#"<|Applause|>": "👏",
#"<|Laughter|>": "😀",
#"<|Cry|>": "😭",
#"<|Sneeze|>": "🤧",
#"<|Breath|>": "",
#"<|Cough|>": "🤧",
#}

def lang_tag_filter(text: str) -> dict:
    """
    Parsing FunASR Identify results, extract labels and plain text content in order

    Args:
        text: ASR Recognized original text, possibly containing multiple labels

    Returns:
        dict: {"language": "zh", "emotion": "SAD", "emoji": "😔", "content": "Hello."} If there are labels,
              {"content": "Plain Text"} If no tag

    Examples:
        FunASR Output format:<|Languages|><|Emotion.|><|Events|><|Other Options|>Original
        >>> lang_tag_filter("<|zh|><|SAD|><|Speech|><|withitn|>Hello, test.")
        {"language": "zh", "emotion": "SAD", "emoji": "😔", "content": "Hello, test."}
        >>> lang_tag_filter("<|en|><|HAPPY|><|Speech|><|withitn|>Hello hello.")
        {"language": "en", "emotion": "HAPPY", "emoji": "🙂", "content": "Hello hello."}
        >>> lang_tag_filter("plain text")
        {"content": "plain text"}
    """
    # Extract all labels (in order)
    tag_pattern = r"<\|([^|]+)\|>"
    all_tags = re.findall(tag_pattern, text)

    # Remove All <|...|> Format labels, get plain text
    clean_text = re.sub(tag_pattern, "", text).strip()
    # SenseVoice From time to time, the word output spaces for Japanese etc. (e.g. "Today") の こと を」）, Remove spaces between Chinese characters;
    # Korean, English wordspaces are not affected
    clean_text = re.sub(
        r"(?<=[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60])\s+"
        r"(?=[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60])",
        "",
        clean_text,
    )

    # Keeps the structure of the return consistent and avoids the caller misreading the plain text as a dictionary.
    if not all_tags:
        return {"content": clean_text}

    # According to FunASR , and return dict
    language = all_tags[0] if len(all_tags) > 0 else "zh"
    emotion = all_tags[1] if len(all_tags) > 1 else "NEUTRAL"
    # event = all_tags[2] if len(all_tags) > 2 else "Speech"  # Organisation

    result = {
        "content": clean_text,
        "language": language,
        "emotion": emotion,
        #"event": event,
    }

    # Add emoji Map
    if emotion in EMOTION_EMOJI_MAP:
        result["emotion"] = EMOTION_EMOJI_MAP[emotion]
    # Organisation
    # if event in EVENT_EMOJI_MAP:
    # result["event"] = EVENT_EMOJI_MAP[event]

    return result
