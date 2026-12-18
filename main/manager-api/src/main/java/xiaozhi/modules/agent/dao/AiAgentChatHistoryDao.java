package xiaozhi.modules.agent.dao;

import java.util.List;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.core.metadata.IPage;

import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.agent.entity.AgentChatHistoryEntity;

/**
 * DAO for agent chat history records in {@link AgentChatHistoryEntity}
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
@Mapper
public interface AiAgentChatHistoryDao extends BaseMapper<AgentChatHistoryEntity> {

    /**
     * Query the agent's sessions with pagination, grouped by session_id
     */
    IPage<AgentChatSessionDTO> selectSessionPage(@Param("page") IPage<AgentChatSessionDTO> page,
            @Param("agentId") String agentId);

    /**
     * Delete chat history by agent ID
     *
     * @param agentId agent ID
     */
    void deleteHistoryByAgentId(String agentId);

    /**
     * Delete audio IDs by agent ID
     *
     * @param agentId agent ID
     */
    void deleteAudioIdByAgentId(String agentId);

    /**
     * Get all audio IDs by agent ID
     *
     * @param agentId agent ID
     * @return list of audio IDs
     */
    List<String> getAudioIdsByAgentId(String agentId);

    /**
     * Delete audio in batches
     *
     * @param audioIds list of audio IDs
     */
    void deleteAudioByIds(@Param("audioIds") List<String> audioIds);
}
