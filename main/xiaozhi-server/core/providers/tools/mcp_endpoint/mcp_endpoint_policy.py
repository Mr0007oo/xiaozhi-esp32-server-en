"""Load the MCP endpoint tool-disable policy from connection configuration.

Return the original tool names that are disabled. Do not store policy state
globally. Older management versions may omit mcp_endpoint_disabled_tools; an
omitted setting is treated as an empty set. If the field is present but
malformed, callers must fail closed and disable the endpoint.
"""


class MCPEndpointPolicyError(Exception):
    """Raised when a configured disable policy is malformed or cannot be verified."""


def load_disabled_tools(config) -> frozenset:
    """Load disabled tool names from the connection configuration.

    :param config: Connection configuration dictionary (conn.config).
    :return: Original tool names to disable; empty if none are configured.
    :raises MCPEndpointPolicyError: If the policy field is malformed.
    """
    if not isinstance(config, dict):
        raise MCPEndpointPolicyError("Connection configuration is missing; cannot verify the disable policy.")
    raw = config.get("mcp_endpoint_disabled_tools")
    if raw is None:
        # The old version managementend did not send the field down, and it was compatible with the empty collection
        return frozenset()
    if not isinstance(raw, list) or not all(isinstance(name, str) for name in raw):
        raise MCPEndpointPolicyError("mcp_endpoint_disabled_tools Must be a string array")
    return frozenset(raw)
