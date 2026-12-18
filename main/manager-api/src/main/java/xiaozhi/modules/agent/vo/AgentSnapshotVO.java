package xiaozhi.modules.agent.vo;

import java.util.Date;
import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;
import xiaozhi.modules.agent.dto.AgentSnapshotDataDTO;

@Data
@Schema(description = "Agent configuration snapshot")
public class AgentSnapshotVO {
    private String id;
    private String agentId;
    @Schema(description = "Owner user ID, identifying the owner of the agent associated with this snapshot")
    private Long userId;
    private Integer versionNo;
    private List<String> changedFields;
    private List<String> fieldOrder;
    private String source;
    @Schema(description = "Source snapshot ID for restoration; present only on restored versions")
    private String restoreFromSnapshotId;
    @Schema(description = "Source version number for restoration; present only on restored versions")
    private Integer restoreFromVersionNo;
    @Schema(description = "Creator, identifying the user who triggered this snapshot write")
    private Long creator;
    private Date createdAt;
    private AgentSnapshotDataDTO snapshotData;
    private AgentSnapshotDataDTO afterSnapshotData;
    @Schema(description = "Redacted current configuration for the restore preview; present only in the details response")
    private AgentSnapshotDataDTO currentSnapshotData;
    @Schema(description = "Fingerprint of the current configuration state for the restore preview; present only in the details response")
    private String currentStateToken;
}
