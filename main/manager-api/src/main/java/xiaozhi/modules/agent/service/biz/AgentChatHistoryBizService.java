package xiaozhi.modules.agent.service.biz;

import xiaozhi.modules.agent.dto.AgentChatHistoryReportDTO;

/**
 * Agent chat history business logic layer
 *
 * @author Goody
 * @version 1.0, 2025/4/30
 * @since 1.0.0
 */
public interface AgentChatHistoryBizService {

    /**
     * Report chat history
     *
     * @param agentChatHistoryReportDTO input containing the information required to report chat history,
     *                                  such as device MAC address, file type, and content
     * @return upload result: true for success, false for failure
     */
    Boolean report(AgentChatHistoryReportDTO agentChatHistoryReportDTO);
}
