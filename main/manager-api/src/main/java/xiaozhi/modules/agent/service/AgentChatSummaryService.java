package xiaozhi.modules.agent.service;

/**
 * Agent chat history summarization service interface
 */
public interface AgentChatSummaryService {

    /**
     * Generate a chat history summary by session ID and save it to agent memory
     * 
     * @param sessionId session ID
     * @return save result
     */
    boolean generateAndSaveChatSummary(String sessionId);

    /**
     * Generate and save a chat title by session ID
     *
     * @param sessionId session ID
     * @return whether the operation succeeded
     */
    boolean generateAndSaveChatTitle(String sessionId);
}