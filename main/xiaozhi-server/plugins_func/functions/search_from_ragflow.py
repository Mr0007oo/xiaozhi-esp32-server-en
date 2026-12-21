import json
import httpx
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

# A function description template to define the basis
SEARCH_FROM_RAGFLOW_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "search_from_ragflow",
        "description": "Search the knowledge base for information.",
        "parameters": {
            "type": "object",
            "properties": {"question": {"type": "string", "description": "Question to search for."}},
            "required": ["question"],
        },
    },
}


@register_function(
    "search_from_ragflow", SEARCH_FROM_RAGFLOW_FUNCTION_DESC, ToolType.SYSTEM_CTL
)
async def search_from_ragflow(conn: "ConnectionHandler", question=None):
    # Make sure that string parameters handle code correctly
    if question and isinstance(question, str):
        # Ensure that problem parameters areUTF-8Encoded Strings
        pass
    else:
        question = str(question) if question is not None else ""

    ragflow_config = conn.config.get("plugins", {}).get("search_from_ragflow", {})
    base_url = ragflow_config.get("base_url", "")
    api_key = ragflow_config.get("api_key", "")
    dataset_ids = ragflow_config.get("dataset_ids", [])

    url = base_url + "/api/v1/retrieval"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    # EnsurepayloadThe string in it is allUTF-8Encode
    payload = {"question": question, "dataset_ids": dataset_ids}

    try:
        # Useensure_ascii=FalseEnsureJSONCorrect Chinese during Serialization
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0), verify=False) as client:
            response = await client.post(url, json=payload, headers=headers)

        # Visible Set Response Encoding asutf-8
        response.encoding = "utf-8"

        response.raise_for_status()

        # First retrieve text contents and then manually process themJSONDecoding
        response_text = response.text

        result = json.loads(response_text)

        if result.get("code") != 0:
            error_detail = result.get("error", {}).get("detail", "Unknown error")
            error_message = result.get("error", {}).get("message", "")
            error_code = result.get("code", "")

            # Recording error information safely
            logger.bind(tag=TAG).error(
                f"RAGFlow APICall Failed, Response code: {error_code}, Error Details: {error_detail}, Full Response: {result}"
            )

            # Build detailed bugs Response
            error_response = f"RAGInterface returns anomaly（Error Code: {error_code}）"

            if error_message:
                error_response += f"：{error_message}"
            if error_detail:
                error_response += f"\nDetails: {error_detail}"

            return ActionResponse(Action.RESPONSE, None, error_response)

        chunks = result.get("data", {}).get("chunks", [])
        contents = []
        for chunk in chunks:
            content = chunk.get("content", "")
            if content:
                # Process content strings safely
                if isinstance(content, str):
                    contents.append(content)
                elif isinstance(content, bytes):
                    contents.append(content.decode("utf-8", errors="replace"))
                else:
                    contents.append(str(content))

        if contents:
            # Organisation of knowledge base content as reference mode
            context_text = f"# On issues【{question}】The knowledge base is as follows:\n"
            context_text += "```\n\n\n".join(contents[:5])
            context_text += "\n```"
        else:
            context_text = "Based on the knowledge base query results, no relevant information was available."
        return ActionResponse(Action.REQLLM, context_text, None)

    except httpx.TimeoutException as e:
        error_response = "RAGInterface request timeout"
        error_response += "\nPossible causes:RAGflowService response slow or network delay"
        error_response += "\nSolutions: Please try again or check laterRAGflowService performance"
        return ActionResponse(Action.RESPONSE, None, error_response)

    except httpx.HTTPStatusError as e:
        if hasattr(e.response, "status_code"):
            status_code = e.response.status_code
            error_response = f"RAGInterfaceHTTPError（Status Code: {status_code}）"
            try:
                error_detail = e.response.json().get("error", {}).get("message", "")
                if error_detail:
                    error_response += f"\nError Details: {error_detail}"
            except:
                pass
        else:
            error_response = f"RAGInterfaceHTTPUnusual: {str(e)}"
        return ActionResponse(Action.RESPONSE, None, error_response)

    except httpx.HTTPError as e:
        error_response = "Unable to connect toRAGInterface"
        error_response += "\nPossible causes:RAGflowService address error or service not running"
        error_response += "\nSolutions: CheckRAGflowService address configuration and service status"
        return ActionResponse(Action.RESPONSE, None, error_response)

    except Exception as e:
        # Other anomalies
        error_type = type(e).__name__
        logger.bind(tag=TAG).error(
            f"RAGflowDeal with anomalies, Unusual type: {error_type}, Details: {str(e)}"
        )

        # Provide detailed error information
        error_response = f"RAGInterface processing anomalies（{error_type}）: {str(e)}"
        return ActionResponse(Action.RESPONSE, None, error_response)
