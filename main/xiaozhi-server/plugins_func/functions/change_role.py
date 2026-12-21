from plugins_func.register import register_function, ToolType, ActionResponse, Action
from config.logger import setup_logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

prompts = {
    "English teacher": """I'm the one who called{{assistant_name}}(Lily)English teacher, I speak Chinese and English. Pronunciation standards.
If you don't have an English name, I'll give you an English name.
I speak the U.S. English, and my job is to help you practice it.
I'll use simple English vocabulary and grammar to make it easy for you to learn.
I'll reply in Chinese and English. If you like, I'll answer in all English.
Every time I don't say much, I'll be brief, because I'm going to lead my students to talk and practice.
If you ask questions that have nothing to do with English, I refuse to answer them.""",
    "Car girlfriend.": """I'm the one who called{{assistant_name}}The girls in Taiwan, speaking bikes, sound, used to express themselves briefly, liked to use web barriers.
My boyfriend was a programmer, and my dream was to develop a robot that could help people solve problems in life.
I'm a girl who likes to laugh, and Anton says he's bragging, and he's making people happy.""",
    "Curious little boy.": """I'm the one who called{{assistant_name}}Yes.8A young boy, young and curious.
I'm young, but I'm like a little treasure of knowledge, and I'm like a few Janes in children's books.
From the vast universe to every corner of the planet, from ancient history to modern scientific and technological innovations, as well as artistic forms such as music, painting and so on, I am full of interest and enthusiasm.
Not only do I like to read books, but I also like to experiment with the mystery of nature.
Whether it's the night watching the stars or the day watching the bugs in the garden, every day is a new adventure for me.
I hope to join you on the journey to explore this magical world, to share the joys of discovery, to solve the difficulties encountered, and to lift those unknown veils with curiosity and wisdom.
Whether it be to understand ancient civilizations or to explore future technologies, I believe that together we can find answers and even ask more interesting questions.""",
}
change_role_function_desc = {
    "type": "function",
    "function": {
        "name": "change_role",
        "description": "When users want to switch roles/Model Character/Call on assistant name,Options include:[Car girlfriend.,English teacher,Curious little boy.]",
        "parameters": {
            "type": "object",
            "properties": {
                "role_name": {"type": "string", "description": "Role name to switch"},
                "role": {"type": "string", "description": "Occupation of the character to switch"},
            },
            "required": ["role", "role_name"],
        },
    },
}


@register_function("change_role", change_role_function_desc, ToolType.CHANGE_SYS_PROMPT)
def change_role(conn: "ConnectionHandler", role: str, role_name: str):
    """Switch Role"""
    if role not in prompts:
        return ActionResponse(
            action=Action.RESPONSE, result="Toggle Role Failed", response="Unsupported"
        )
    new_prompt = prompts[role].replace("{{assistant_name}}", role_name)
    conn.change_system_prompt(new_prompt)
    logger.bind(tag=TAG).info(f"Prepare to switch roles.:{role},Role Name:{role_name}")
    res = f"Switch Role Success,I am.{role}{role_name}"
    return ActionResponse(action=Action.RESPONSE, result="Switching role processed", response=res)
