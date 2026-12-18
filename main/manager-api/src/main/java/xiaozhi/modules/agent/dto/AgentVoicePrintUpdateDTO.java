package xiaozhi.modules.agent.dto;

import lombok.Data;

/**
 * DTO for updating an agent voiceprint
 *
 * @author zjy
 */
@Data
public class AgentVoicePrintUpdateDTO {
    /**
     * Agent voiceprint ID
     */
    private String id;
    /**
     * Audio file ID
     */
    private String audioId;
    /**
     * Name of the person associated with the voiceprint
     */
    private String sourceName;
    /**
     * Description of the person associated with the voiceprint
     */
    private String introduce;
}
