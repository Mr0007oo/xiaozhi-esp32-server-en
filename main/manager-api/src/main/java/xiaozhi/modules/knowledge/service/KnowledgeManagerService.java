package xiaozhi.modules.knowledge.service;

import java.util.List;

/**
 * Domain orchestration service for the knowledge base module.
 * Handles complex workflows across KnowledgeBase and KnowledgeFiles, eliminating circular dependencies between services.
 */
public interface KnowledgeManagerService {

    /**
     * Cascade-delete a knowledge base and all its documents (including local DB and remote RAGFlow data).
     * 
     * @param datasetId knowledge base ID
     */
    void deleteDatasetWithFiles(String datasetId);

    /**
     * Cascade-delete multiple knowledge bases.
     * 
     * @param datasetIds list of knowledge base IDs
     */
    void batchDeleteDatasetsWithFiles(List<String> datasetIds);
}
