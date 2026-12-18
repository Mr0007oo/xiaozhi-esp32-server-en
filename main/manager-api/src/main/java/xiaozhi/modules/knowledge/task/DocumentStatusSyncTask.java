package xiaozhi.modules.knowledge.task;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import lombok.AllArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import xiaozhi.modules.knowledge.service.KnowledgeFilesService;

/**
 * Scheduled task for synchronizing knowledge base document statuses.
 * 
 * Responsibilities:
 * 1. Automatically scan documents in the "RUNNING" (being parsed) state.
 * 2. Call the RAGFlow API to get the latest status.
 * 3. Update the database when a status changes (RUNNING -> SUCCESS/FAIL).
 * 4. [Important] On successful parsing, update knowledge base statistics (TokenCount).
 */
@Component
@AllArgsConstructor
@Slf4j
public class DocumentStatusSyncTask {

    private final KnowledgeFilesService knowledgeFilesService;

    /**
     * Synchronize every 30 seconds.
     * Use fixedDelay so the next run starts 30 seconds after the previous run finishes, preventing a backlog.
     */
    @Scheduled(fixedDelay = 30000)
    public void syncRunningDocuments() {
        try {
            // log.debug("Starting document status synchronization task...");
            knowledgeFilesService.syncRunningDocuments();
        } catch (Exception e) {
            log.error("Document status synchronization task failed", e);
        }
    }
}
