package xiaozhi.modules.agent.service;


import java.util.List;

/**
 * Service for agent MCP endpoints
 *
 * @author zjy
 */
public interface AgentMcpAccessPointService {
    /**
     * Get an agent's MCP endpoint address
     * @param id agent ID
     * @return MCP endpoint address
     */
   String getAgentMcpAccessAddress(String id);

    /**
     * Get the existing tool list for an agent's MCP endpoint
     * @param id agent ID
     * @return tool list
     */
   List<String> getAgentMcpToolsList(String id);
}
