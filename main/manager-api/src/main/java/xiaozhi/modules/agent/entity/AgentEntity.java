package xiaozhi.modules.agent.entity;

import java.math.BigDecimal;
import java.util.Date;
import java.util.List;
import java.util.Map;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.baomidou.mybatisplus.extension.handlers.JacksonTypeHandler;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@TableName(value = "ai_agent", autoResultMap = true)
@Schema(description = "Agent information")
public class AgentEntity {

    @TableId(type = IdType.ASSIGN_UUID)
    @Schema(description = "Unique agent identifier")
    private String id;

    @Schema(description = "Owner user ID")
    private Long userId;

    @Schema(description = "Agent code")
    private String agentCode;

    @Schema(description = "Agent name")
    private String agentName;

    @Schema(description = "Speech recognition model ID")
    private String asrModelId;

    @Schema(description = "Voice activity detection ID")
    private String vadModelId;

    @Schema(description = "Large language model ID")
    private String llmModelId;

    @Schema(description = "Small language model ID")
    private String slmModelId;

    @Schema(description = "VLLM model ID")
    private String vllmModelId;

    @Schema(description = "Speech synthesis model ID")
    private String ttsModelId;

    @Schema(description = "Voice ID")
    private String ttsVoiceId;

    @Schema(description = "Voice language")
    private String ttsLanguage;

    @Schema(description = "TTS volume")
    private Integer ttsVolume;

    @Schema(description = "TTS speed")
    private Integer ttsRate;

    @Schema(description = "TTS pitch")
    private Integer ttsPitch;

    @Schema(description = "Memory model ID")
    private String memModelId;

    @Schema(description = "Intent model ID")
    private String intentModelId;

    @Schema(description = "Chat history setting (0: do not record, 1: record text only, 2: record text and audio)")
    private Integer chatHistoryConf;

    @Schema(description = "Persona settings")
    private String systemPrompt;

    @Schema(description = "Summary memory", example = "Build an evolving dynamic memory network that preserves key information within limited space while intelligently maintaining its evolution over time.\n" +
            "Summarize important information about the user from conversations to provide more personalized service in future interactions.", requiredMode = Schema.RequiredMode.NOT_REQUIRED)
    private String summaryMemory;

    @Schema(description = "Language code")
    private String langCode;

    @Schema(description = "Interaction language")
    private String language;

    @Schema(description = "List of original tool names disabled for the MCP endpoint")
    @TableField(value = "mcp_endpoint_disabled_tools", typeHandler = JacksonTypeHandler.class)
    private List<String> mcpEndpointDisabledTools;

    @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.ALWAYS)
    @Schema(description = "Original tool names disabled for each shared MCP service")
    @TableField(value = "mcp_server_disabled_tools", typeHandler = JacksonTypeHandler.class)
    private Map<String, List<String>> mcpServerDisabledTools;

    @Schema(description = "Sort order")
    private Integer sort;

    @Schema(description = "Creator")
    private Long creator;

    @Schema(description = "Creation time")
    private Date createdAt;

    @Schema(description = "Updater")
    private Long updater;

    @Schema(description = "Update time")
    private Date updatedAt;
}
