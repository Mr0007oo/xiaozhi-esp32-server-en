package xiaozhi.modules.agent.dto;

import java.time.LocalDateTime;

import lombok.Data;

/**
 * Agent session list DTO
 */
@Data
public class AgentChatSessionDTO {
    /**
     * Session ID
     */
    private String sessionId;

    /**
     * Session time (millisecond timestamp, displayed in the frontend's local time zone)
     */
    private Long createdAtTimestamp;

    /**
     * Session time (database wall-clock time without a time zone)
     *
     * @deprecated For compatibility with older clients only. New code should always read {@link #createdAtTimestamp}.
     *             Remove this field once older web and app clients are retired.
     */
    @Deprecated
    private LocalDateTime createdAt;

    /**
     * Number of messages
     */
    private Integer chatCount;

    /**
     * Session title
     */
    private String title;
}
