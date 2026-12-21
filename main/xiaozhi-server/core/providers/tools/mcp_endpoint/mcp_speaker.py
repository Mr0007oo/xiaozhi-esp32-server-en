"""Attach speaker identification to MCP endpoint tool calls.

Tool parameters remain as given in the model. Identified. MCP Yes. params._meta Lee,
The service on the endpoint is readable and the non-reading service is ignored by agreement.
"""

from typing import Any, Dict, Optional

from core.utils.voiceprint_provider import UNKNOWN_SPEAKER_NAME


def should_forward_speaker(config: Optional[dict]) -> bool:
    """mcp_forward_speaker The default is open. Visible false No identity attached."""
    if not isinstance(config, dict):
        return True
    value = config.get("mcp_forward_speaker", True)
    if value is None:
        return True
    return str(value).strip().lower() in ("true", "1", "yes")


def speaker_call_meta(speaker_id: Any, speaker_name: Any) -> Optional[Dict[str, str]]:
    """Return with real identity _meta; If not, return None, The caller does not write this field."""
    meta: Dict[str, str] = {}
    if isinstance(speaker_id, str):
        speaker_id = speaker_id.strip()
        if speaker_id:
            meta["speakerId"] = speaker_id
    if isinstance(speaker_name, str):
        speaker_name = speaker_name.strip()
        if speaker_name and speaker_name != UNKNOWN_SPEAKER_NAME:
            meta["speakerName"] = speaker_name
    return meta or None


def build_mcp_endpoint_tool_payload(
    tool_call_id: int,
    name: str,
    arguments: Dict[str, Any],
    meta: Optional[Dict[str, str]] = None,
) -> dict:
    """assembly tools/call.meta It's empty. _meta, Quoted in Dictionary arguments."""
    params: Dict[str, Any] = {"name": name, "arguments": arguments}
    if meta:
        params["_meta"] = meta
    return {
        "jsonrpc": "2.0",
        "id": tool_call_id,
        "method": "tools/call",
        "params": params,
    }
