package xiaozhi.modules.agent.service;

import java.util.List;

import xiaozhi.modules.agent.dto.AgentVoicePrintSaveDTO;
import xiaozhi.modules.agent.dto.AgentVoicePrintUpdateDTO;
import xiaozhi.modules.agent.vo.AgentVoicePrintVO;

/**
 * Service for agent voiceprints
 *
 * @author zjy
 */
public interface AgentVoicePrintService {
    /**
     * Add a new voiceprint for an agent
     *
     * @param dto data for saving the agent voiceprint
     * @return T: success, F: failure
     */
    boolean insert(AgentVoicePrintSaveDTO dto);

    /**
     * Delete the specified agent voiceprint
     *
     * @param userId       ID of the currently logged-in user
     * @param voicePrintId voiceprint ID
     * @return whether the operation succeeded: T: success, F: failure
     */
    boolean delete(Long userId, String voicePrintId);

    /**
     * Get all voiceprints for the specified agent
     *
     * @param userId  ID of the currently logged-in user
     * @param agentId agent ID
     * @return collection of voiceprint data
     */
    List<AgentVoicePrintVO> list(Long userId, String agentId);

    /**
     * Update the specified agent voiceprint
     *
     * @param userId ID of the currently logged-in user
     * @param dto    updated voiceprint data
     * @return whether the operation succeeded: T: success, F: failure
     */
    boolean update(Long userId, AgentVoicePrintUpdateDTO dto);

}
