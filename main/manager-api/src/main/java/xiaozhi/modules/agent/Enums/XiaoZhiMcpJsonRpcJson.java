package xiaozhi.modules.agent.Enums;

import xiaozhi.common.utils.JsonUtils;
import xiaozhi.common.utils.JsonRpcTwo;

import java.util.Map;


/**
 * Xiaozhi MCP JSON-RPC request JSON
 */
public class XiaoZhiMcpJsonRpcJson {
    // JSON for a Xiaozhi MCP initialization request
    private static final String INITIALIZE_JSON;
    // JSON for the notification returned after successful Xiaozhi MCP initialization
    private static final String NOTIFICATIONS_INITIALIZED_JSON;
    // JSON for a Xiaozhi MCP request to retrieve the tool list
    private static final String TOOLS_LIST_REQUEST;
    // Lazy loading
    static {
        INITIALIZE_JSON = JsonUtils.toJsonString(new JsonRpcTwo("initialize",
                Map.of(
                        "protocolVersion", "2024-11-05",
                        "capabilities", Map.of(
                                "roots", Map.of("listChanged", false),
                                "sampling", Map.of()),
                        "clientInfo", Map.of(
                                "name", "xz-mcp-broker",
                                "version", "0.0.1")),
                1));
        NOTIFICATIONS_INITIALIZED_JSON = "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}";
        TOOLS_LIST_REQUEST = JsonUtils.toJsonString(new JsonRpcTwo("tools/list", null, 2));
    }
    public static String getInitializeJson(){
        return INITIALIZE_JSON;
    }
    public static String getNotificationsInitializedJson(){
        return NOTIFICATIONS_INITIALIZED_JSON;
    }
    public static String getToolsListJson(){
        return TOOLS_LIST_REQUEST;
    }

    /**
     * Paginated tools/list request; when cursor is empty, behaves like the no-argument version
     */
    public static String getToolsListJson(String cursor){
        if (cursor == null || cursor.isEmpty()) {
            return TOOLS_LIST_REQUEST;
        }
        return JsonUtils.toJsonString(new JsonRpcTwo("tools/list",
                Map.of("cursor", cursor), 2));
    }

}
