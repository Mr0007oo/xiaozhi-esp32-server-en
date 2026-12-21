import requests
from requests.exceptions import RequestException
from config.logger import setup_logging
from core.providers.llm.base import LLMProviderBase

TAG = __name__
logger = setup_logging()


class LLMProvider(LLMProviderBase):
    def __init__(self, config):
        self.agent_id = config.get("agent_id")  #Correspond agent_id
        self.api_key = config.get("api_key")
        self.base_url = config.get("base_url", config.get("url"))  #Default Use base_url
        self.api_url = f"{self.base_url}/api/conversation/process"  #Spell complete. API URL

    def response(self, session_id, dialogue, **kwargs):
        # home assistantThe voice assistant has his own intention.xiaozhi aiAll you have to do is pass what the user says to you.home assistantYeah.

        # Extract Last role Yes 'user' Yes. content
        input_text = None
        if isinstance(dialogue, list):  #Ensure dialogue A list
            # Turn around. Find the last one. role Yes 'user' Message
            for message in reversed(dialogue):
                if message.get("role") == "user":  #Found it. role Yes 'user' Message
                    input_text = message.get("content", "")
                    break  #Exit cycle as soon as found

        # Construct requested data
        payload = {
            "text": input_text,
            "agent_id": self.agent_id,
            "conversation_id": session_id,  #Use session_id As conversation_id
        }
        # Set Request Header
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Launch POST Request
        with requests.post(self.api_url, json=payload, headers=headers) as response:
            # Check if the request is successful
            response.raise_for_status()

            # Parsing Return Data
            data = response.json()
        speech = (
            data.get("response", {})
            .get("speech", {})
            .get("plain", {})
            .get("speech", "")
        )

        # Returns generated content
        if speech:
            yield speech
        else:
            logger.bind(tag=TAG).warning("API Return data not available speech Contents")

    def response_with_functions(self, session_id, dialogue, functions=None):
        logger.bind(tag=TAG).error(
            f"homeassistantNot supported（function call）, Suggest other intent to identify"
        )
