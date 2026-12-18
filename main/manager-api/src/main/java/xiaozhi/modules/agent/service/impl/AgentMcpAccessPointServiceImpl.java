package xiaozhi.modules.agent.service.impl;

import java.net.URI;
import java.net.URISyntaxException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;

import org.apache.commons.lang3.StringUtils;
import org.springframework.stereotype.Service;

import cn.hutool.crypto.digest.DigestUtil;
import lombok.AllArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import xiaozhi.common.constant.Constant;
import xiaozhi.common.utils.AESUtils;
import xiaozhi.common.utils.JsonUtils;
import xiaozhi.modules.agent.Enums.XiaoZhiMcpJsonRpcJson;
import xiaozhi.modules.agent.service.AgentMcpAccessPointService;
import xiaozhi.modules.sys.service.SysParamsService;
import xiaozhi.modules.sys.utils.WebSocketClientManager;

@AllArgsConstructor
@Service
@Slf4j
public class AgentMcpAccessPointServiceImpl implements AgentMcpAccessPointService {
    // Maximum pages for tools/list to prevent an infinite loop if the endpoint keeps returning nextCursor
    private static final int MAX_TOOLS_LIST_PAGES = 50;

    private SysParamsService sysParamsService;

    @Override
    public String getAgentMcpAccessAddress(String id) {
        // Get the MCP address
        String url = sysParamsService.getValue(Constant.SERVER_MCP_ENDPOINT, true);
        if (StringUtils.isBlank(url) || "null".equals(url)) {
            return null;
        }
        URI uri = getURI(url);
        // Get the agent MCP URL prefix
        String agentMcpUrl = getAgentMcpUrl(uri);
        // Get the secret
        String key = getSecretKey(uri);
        // Get the encrypted token
        String encryptToken = encryptToken(id, key);
        // URL-encode the token
        String encodedToken = URLEncoder.encode(encryptToken, StandardCharsets.UTF_8);
        // Return the agent MCP path
        agentMcpUrl = "%s/mcp/?token=%s".formatted(agentMcpUrl, encodedToken);
        return agentMcpUrl;
    }

    @Override
    public List<String> getAgentMcpToolsList(String id) {
        String wsUrl = getAgentMcpAccessAddress(id);
        if (StringUtils.isBlank(wsUrl)) {
            return List.of();
        }

        // Replace /mcp with /call
        wsUrl = wsUrl.replace("/mcp/", "/call/");

        try {
            // Create a WebSocket connection with a 15-second timeout
            try (WebSocketClientManager client = WebSocketClientManager.build(
                    new WebSocketClientManager.Builder()
                            .uri(wsUrl)
                            .bufferSize(1024 * 1024)
                            .connectTimeout(8, TimeUnit.SECONDS)
                            .maxSessionDuration(10, TimeUnit.SECONDS))) {

                // Step 1: Send the initialization message and wait for a response
                log.info("Sending MCP initialization message for agent ID: {}", id);
                client.sendText(XiaoZhiMcpJsonRpcJson.getInitializeJson());

                // Wait for the initialization response (id=1); use response-driven handling instead of a fixed delay
                List<String> initResponses = client.listenerWithoutClose(response -> {
                    try {
                        Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                        if (jsonMap != null && Integer.valueOf(1).equals(jsonMap.get("id"))) {
                            // Check for the result field, which indicates successful initialization
                            return jsonMap.containsKey("result") && !jsonMap.containsKey("error");
                        }
                        return false;
                    } catch (Exception e) {
                        log.warn("Failed to parse initialization response: {}", response, e);
                        return false;
                    }
                });

                // Validate the initialization response
                boolean initSucceeded = false;
                for (String response : initResponses) {
                    try {
                        Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                        if (jsonMap != null && Integer.valueOf(1).equals(jsonMap.get("id"))) {
                            if (jsonMap.containsKey("result")) {
                                log.info("MCP initialization succeeded for agent ID: {}", id);
                                initSucceeded = true;
                                break;
                            } else if (jsonMap.containsKey("error")) {
                                log.error("MCP initialization failed for agent ID: {}, error: {}", id, jsonMap.get("error"));
                                return List.of();
                            }
                        }
                    } catch (Exception e) {
                        log.warn("Failed to handle initialization response: {}", response, e);
                    }
                }

                if (!initSucceeded) {
                    log.error("No valid MCP initialization response received for agent ID: {}", id);
                    return List.of();
                }

                // Step 2: Send the initialization-complete notification only after receiving the initialize response
                log.info("Sending MCP initialization-complete notification for agent ID: {}", id);
                client.sendText(XiaoZhiMcpJsonRpcJson.getNotificationsInitializedJson());

                // Step 3: Fetch tool lists page by page, following nextCursor until all pages are retrieved
                List<String> allTools = new ArrayList<>();
                String cursor = null;
                for (int page = 0; page < MAX_TOOLS_LIST_PAGES; page++) {
                    log.info("Sending MCP tools/list request for agent ID: {}, page {}, cursor: {}", id, page + 1, cursor);
                    client.sendText(XiaoZhiMcpJsonRpcJson.getToolsListJson(cursor));

                    // Wait for this page's tool-list response (id=2); keep the connection open for subsequent pages
                    List<String> toolsResponses = client.listenerWithoutClose(response -> {
                        try {
                            Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                            return jsonMap != null && Integer.valueOf(2).equals(jsonMap.get("id"));
                        } catch (Exception e) {
                            log.warn("Failed to parse tool-list response: {}", response, e);
                            return false;
                        }
                    });

                    String nextCursor = null;
                    for (String response : toolsResponses) {
                        try {
                            Map<String, Object> jsonMap = JsonUtils.parseMap(response);
                            if (jsonMap != null && Integer.valueOf(2).equals(jsonMap.get("id"))) {
                                // Check for the result field
                                Object resultObj = jsonMap.get("result");
                                if (resultObj instanceof Map<?, ?>) {
                                    Map<String, Object> resultMap = JsonUtils.toStringObjectMap(resultObj);
                                    Object toolsObj = resultMap.get("tools");
                                    if (toolsObj instanceof List<?>) {
                                        List<Map<String, Object>> toolsList = JsonUtils.toStringObjectMapList(toolsObj);
                                        for (Map<String, Object> tool : toolsList) {
                                            String name = String.class.cast(tool.get("name"));
                                            if (name != null && !allTools.contains(name)) {
                                                allTools.add(name);
                                            }
                                        }
                                    }
                                    Object nextCursorObj = resultMap.get("nextCursor");
                                    if (nextCursorObj instanceof String value && !value.isEmpty()) {
                                        nextCursor = value;
                                    }
                                } else if (jsonMap.containsKey("error")) {
                                    log.error("Failed to get tool list for agent ID: {}, error: {}", id, jsonMap.get("error"));
                                    return List.of();
                                }
                            }
                        } catch (Exception e) {
                            log.warn("Failed to handle tool-list response: {}", response, e);
                        }
                    }

                    if (nextCursor == null) {
                        break;
                    }
                    cursor = nextCursor;
                }

                log.info("Successfully retrieved MCP tool list for agent ID: {}, tool count: {}", id, allTools.size());
                return allTools.stream().sorted().collect(Collectors.toList());

            }
        } catch (Exception e) {
            log.error("Failed to get MCP tool list for agent ID {}: {}", id, e.getMessage());
            return List.of();
        }
    }

    /**
     * Get the URI object
     * 
     * @param url path
     * @return URI object
     */
    private static URI getURI(String url) {
        try {
            return new URI(url);
        } catch (URISyntaxException e) {
            log.error("Invalid path {}:\nError: {}", url, e.getMessage());
            throw new RuntimeException("The MCP address is invalid. Update the MCP endpoint address in Parameter Management.");
        }
    }

    /**
     * Get the secret
     *
     * @param uri MCP address
     * @return secret
     */
    private static String getSecretKey(URI uri) {
        // Get parameters
        String query = uri.getQuery();
        // Get the AES encryption key
        String str = "key=";
        return query.substring(query.indexOf(str) + str.length());
    }

    /**
     * Get the agent MCP endpoint URL
     *
     * @param uri MCP address
     * @return agent MCP endpoint URL
     */
    private String getAgentMcpUrl(URI uri) {
        // Get the protocol
        String wsScheme = (uri.getScheme().equals("https")) ? "wss" : "ws";
        // Get the host, port, and path
        String path = uri.getSchemeSpecificPart();
        // Get the path up to the last slash
        path = path.substring(0, path.lastIndexOf("/"));
        return wsScheme + ":" + path;
    }

    /**
     * Get a token encrypted from the agent ID
     *
     * @param agentId agent ID
     * @param key     encryption key
     * @return encrypted token
     */
    private static String encryptToken(String agentId, String key) {
        // Encrypt the agent ID using MD5
        String md5 = DigestUtil.md5Hex(agentId);
        // Text to encrypt with AES
        String json = "{\"agentId\": \"%s\"}".formatted(md5);
        // Generate the token value
        return AESUtils.encrypt(key, json);
    }
}
