package xiaozhi.modules.agent.service;

import java.util.List;
import java.util.Map;

import com.baomidou.mybatisplus.extension.repository.IRepository;

import xiaozhi.common.page.PageData;
import xiaozhi.modules.agent.dto.AgentChatHistoryDTO;
import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.agent.entity.AgentChatHistoryEntity;
import xiaozhi.modules.agent.vo.AgentChatHistoryUserVO;

/**
 * Service for agent chat history
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
public interface AgentChatHistoryService extends IRepository<AgentChatHistoryEntity> {

    /**
     * Get the session list by agent ID
     *
     * @param params query parameters containing agentId, page, and limit
     * @return paginated session list
     */
    PageData<AgentChatSessionDTO> getSessionListByAgentId(Map<String, Object> params);

    /**
     * Get chat history by session ID
     *
     * @param agentId   agent ID
     * @param sessionId session ID
     * @return chat history list
     */
    List<AgentChatHistoryDTO> getChatHistoryBySessionId(String agentId, String sessionId);

    /**
     * Get the agent ID by session ID
     *
     * @param sessionId session ID
     * @return agent ID
     */
    String getAgentIdBySessionId(String sessionId);

    /**
     * Delete chat history by agent ID
     *
     * @param agentId     agent ID
     * @param deleteAudio whether to delete audio
     * @param deleteText  whether to delete text
     */
    void deleteByAgentId(String agentId, Boolean deleteAudio, Boolean deleteText);

    /**
     * Get the 50 most recent user chat history records, including audio, by agent ID
     *
     * @param agentId agent ID
     * @return chat history list (user messages only)
     */
    List<AgentChatHistoryUserVO> getRecentlyFiftyByAgentId(String agentId);

    /**
     * Get chat content by audio data ID
     *
     * @param audioId audio ID
     * @return chat content
     */
    String getContentByAudioId(String audioId);

    /**
     * Get the agent ID by audio ID
     *
     * @param audioId audio ID
     * @return agent ID
     */
    String getAgentIdByAudioId(String audioId);


    /**
     * Check whether this audio ID belongs to this agent
     *
     * @param audioId audio ID
     * @param agentId agent ID
     * @return T: belongs to this agent, F: does not belong
     */
    boolean isAudioOwnedByAgent(String audioId,String agentId);
}
