from abc import ABC, abstractmethod
from typing import List, Dict
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class IntentProviderBase(ABC):
    def __init__(self, config):
        self.config = config

    def set_llm(self, llm):
        self.llm = llm
        # Get Model Name and Type Information
        model_name = getattr(llm, "model_name", str(llm.__class__.__name__))
        # Record more detailed logs
        logger.bind(tag=TAG).info(f"Intentional Recognition SettingsLLM: {model_name}")

    @abstractmethod
    async def detect_intent(self, conn, dialogue_history: List[Dict], text: str) -> str:
        """
        Test the user's intention for the last sentence.
        Args:
            dialogue_history: Dialogue history list, each of which containsroleandcontent
        Returns:
            Return recognised intent in format as:
            - "Keep chatting."
            - "End Chat"
            - "Play Music Song name" or "Play music randomly"
            - "Query weather Location" or "Query weather [Current Location]"
        """
        pass
