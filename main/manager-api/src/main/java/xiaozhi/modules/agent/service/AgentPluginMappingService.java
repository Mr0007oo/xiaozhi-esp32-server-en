package xiaozhi.modules.agent.service;

import java.util.List;

import com.baomidou.mybatisplus.extension.repository.IRepository;

import xiaozhi.modules.agent.entity.AgentPluginMapping;

/**
 * @description Database operations for the ai_agent_plugin_mapping table (agent-plugin mappings)
 * @createDate 2025-05-25 22:33:17
 */
public interface AgentPluginMappingService extends IRepository<AgentPluginMapping> {

    /**
     * Get plugin parameters by agent ID
     *
     * @param agentId
     * @return
     */
    List<AgentPluginMapping> agentPluginParamsByAgentId(String agentId);

    /**
     * Delete plugin parameters by agent ID
     *
     * @param agentId
     */
    void deleteByAgentId(String agentId);

    /**
     * Delete plugin mappings for all agents by plugin ID
     *
     * @param pluginId plugin ID
     */
    void deleteByPluginId(String pluginId);
}
