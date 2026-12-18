package xiaozhi.modules.agent.dto;

import java.io.Serializable;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

/**
 * Agent creation DTO
 * Used only to create agents. It omits id, agentCode, and sort, which are generated or defaulted by the system.
 */
@Data
@Schema(description = "Agent creation request")
public class AgentCreateDTO implements Serializable {
    private static final long serialVersionUID = 1L;

    @Schema(description = "Agent name", example = "Customer Service Assistant")
    @NotBlank(message = "Agent name cannot be blank")
    private String agentName;
}