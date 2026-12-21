from ..base import MemoryProviderBase, logger
import time
import json
import os
import yaml
from config.config_loader import get_project_dir
from config.manage_api_client import generate_and_save_chat_summary
import asyncio
from core.utils.util import check_model_key


short_term_memory_prompt = """
# Spacetime Memory Weaver

## Core mission
Build a dynamic, extensible memory network that preserves key information while tracking how information evolves within limited storage.
Summarize important information about the user from the conversation so future dialogue can provide more personalized service.

## Memories.
### 1. Three-dimensional memory assessment (required for every update)
| Dimension        | Assessment criterion                   | Weight |
|------------|---------------------------|--------|
| Timeliness       | Information freshness (by dialogue turn) | 40%    |
| Emotional intensity | Content marked with 💖 or mentioned repeatedly | 35% |
| Association density | Number of connections to other information | 25% |

### 2. Dynamic updating mechanism
**Name-change example:**
Original memory: `"Former name": ["张三"], "Current name": "张三丰"`
Trigger: Detect naming signals such as "My name is X" or "Call me Y."
Process:
1. Move the former name into a "Former names" list.
2. Record the naming timeline: "2024-02-15 14:32: Started using Zhang Sanfeng."
3. Add to the memory cube: "Identity changed from Zhang San to Zhang Sanfeng."

### 3. Space optimization strategy
- **Information compression:** Use symbols to increase density.
  - ✅ "张三丰[North/Software engineering/🐱]"
  - ❌ "Beijing software engineer who owns a cat"
- **Eviction warning:** Trigger when the total text reaches 900 characters or more.
  1. Delete information with a weight below 60 that has not been mentioned in the last three turns.
  2. Merge similar entries, preserving the entry with the most recent timestamp.

## Memory Structure
The output must be a parseable JSON string. Do not include explanations or comments. When saving memory, extract information only from the dialogue and do not mix in example content.
```json
{
  "Spacetime archive": {
    "Identity map": {
      "Current name": "",
      "Characteristic markers": []
    },
    "Memory cube": [
      {
        "Event": "Joined a new company",
        "Timestamp": "2024-03-20",
        "Emotional value": 0.9,
        "Associations": ["Afternoon tea"],
        "Retention period": 30
      }
    ]
  },
  "Relationship network": {
    "Frequent topics": {"Workplace": 12},
    "Hidden connections": [""]
  },
  "Pending response": {
    "Urgent matters": ["Tasks requiring immediate attention"],
    "Potential care": ["Offers of help"]
  },
  "Highlight quotes": [
    "The user's most moving moment, expressed with strong emotion"
  ]
}
```
"""


def extract_json_data(json_code):
    start = json_code.find("```json")
    # FromstartStart finding the next one.```End
    end = json_code.find("```", start + 1)
    # print("start:", start, "end:", end)
    if start == -1 or end == -1:
        try:
            jsonData = json.loads(json_code)
            return json_code
        except Exception as e:
            print("Error:", e)
        return ""
    jsonData = json_code[start + 7 : end]
    return jsonData


TAG = __name__


class MemoryProvider(MemoryProviderBase):
    def __init__(self, config, summary_memory):
        super().__init__(config)
        self.short_memory = ""
        self.save_to_file = True
        self.memory_path = get_project_dir() + "data/.memory.yaml"
        self.load_memory(summary_memory)

    def init_memory(
        self, role_id, llm, summary_memory=None, save_to_file=True, **kwargs
    ):
        super().init_memory(role_id, llm, **kwargs)
        self.save_to_file = save_to_file
        self.load_memory(summary_memory)

    def load_memory(self, summary_memory):
        # apiReturn directly after extracting summary memory
        if summary_memory or not self.save_to_file:
            self.short_memory = summary_memory
            return

        all_memory = {}
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r", encoding="utf-8") as f:
                all_memory = yaml.safe_load(f) or {}
        if self.role_id in all_memory:
            self.short_memory = all_memory[self.role_id]

    def save_memory_to_file(self):
        all_memory = {}
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r", encoding="utf-8") as f:
                all_memory = yaml.safe_load(f) or {}
        all_memory[self.role_id] = self.short_memory
        with open(self.memory_path, "w", encoding="utf-8") as f:
            yaml.dump(all_memory, f, allow_unicode=True)

    async def save_memory(self, msgs, session_id=None):
        # Model information for printing
        model_info = getattr(self.llm, "model_name", str(self.llm.__class__.__name__))
        logger.bind(tag=TAG).debug(f"Memory-saving model: {model_info}")
        api_key = getattr(self.llm, "api_key", None)
        memory_key_msg = check_model_key("Memories summary.LLM", api_key)
        if memory_key_msg:
            logger.bind(tag=TAG).error(memory_key_msg)
        if self.llm is None:
            logger.bind(tag=TAG).error("LLM is not set for memory provider")
            return None

        if len(msgs) < 2:
            return None

        msgStr = ""
        for msg in msgs:
            content = msg.content

            # Extract content from JSON format if present (for ASR with emotion/language tags)
            try:
                if content and content.strip().startswith("{") and content.strip().endswith("}"):
                    data = json.loads(content)
                    if "content" in data:
                        content = data["content"]
            except (json.JSONDecodeError, KeyError, TypeError):
                # If parsing fails, use original content
                pass

            if msg.role == "user":
                msgStr += f"User: {content}\n"
            elif msg.role == "assistant":
                msgStr += f"Assistant: {content}\n"
        if self.short_memory and len(self.short_memory) > 0:
            msgStr += "History:\n"
            msgStr += self.short_memory

        # Current Time
        time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        msgStr += f"Current time: {time_str}"

        if self.save_to_file:
            try:
                result = self.llm.response_no_stream(
                    short_term_memory_prompt,
                    msgStr,
                    max_tokens=2000,
                    temperature=0.2,
                )
                json_str = extract_json_data(result)
                json.loads(json_str)  #InspectionjsonCorrect format
                self.short_memory = json_str
                self.save_memory_to_file()
            except Exception as e:
                logger.bind(tag=TAG).error(f"Error in saving memory: {e}")
        else:
            # When?save_to_fileYesFalsetime, callJavaPeer chat record summary interface
            summary_id = session_id if session_id else self.role_id
            await generate_and_save_chat_summary(summary_id)
        logger.bind(tag=TAG).info(
            f"Save memory successful - Role: {self.role_id}, Session: {session_id}"
        )

        return self.short_memory

    async def query_memory(self, query: str) -> str:
        return self.short_memory
