from enum import Enum
from typing import Union, Optional


class SentenceType(Enum):
    # Talk phase
    FIRST = "FIRST"  #First sentence
    MIDDLE = "MIDDLE"  #Speaking.
    LAST = "LAST"  #Final sentence


class ContentType(Enum):
    # Content Type
    TEXT = "TEXT"  #Text Contents
    FILE = "FILE"  #Document content
    ACTION = "ACTION"  #Action Contents


class InterfaceType(Enum):
    # Interface Type
    DUAL_STREAM = "DUAL_STREAM"  #Double Stream
    SINGLE_STREAM = "SINGLE_STREAM"  #Single Stream
    NON_STREAM = "NON_STREAM"  #Non-flow


class TTSMessageDTO:
    def __init__(
        self,
        sentence_id: str,
        # Talk phase
        sentence_type: SentenceType,
        # Content Type
        content_type: ContentType,
        # Content details, usually text or audio lyrics that need to be converted
        content_detail: Optional[str] = None,
        # If content type is a file, the file path is required
        content_file: Optional[str] = None,
    ):
        self.sentence_id = sentence_id
        self.sentence_type = sentence_type
        self.content_type = content_type
        self.content_detail = content_detail
        self.content_file = content_file
