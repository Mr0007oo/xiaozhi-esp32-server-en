package xiaozhi.modules.agent.dto;

import java.io.Serializable;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

/**
 * Agent memory update DTO
 */
@Data
@Schema(description = "Agent memory update")
public class AgentMemoryDTO implements Serializable {
    private static final long serialVersionUID = 1L;

    @Schema(description = "Memory summary", example = "Build an evolving memory network that preserves key information within a limited space while intelligently tracking how information changes over time.\n" +
            "Summarize important user information from conversation history to provide more personalized service in future conversations.", requiredMode = Schema.RequiredMode.NOT_REQUIRED)
    private String summaryMemory;
}
