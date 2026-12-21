package xiaozhi.modules.knowledge.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.knowledge.dto.KnowledgeBaseDTO;
import xiaozhi.modules.knowledge.entity.KnowledgeBaseEntity;
import xiaozhi.modules.model.dto.ModelBasicInfoDTO;

/**
 * Knowledge base service interface.
 */
public interface KnowledgeBaseService extends BaseService<KnowledgeBaseEntity> {

    /**
     * Get a paginated list of knowledge bases.
     * 
     * @param knowledgeBaseDTO search criteria
     * @param page             page number
     * @param limit            number of items per page
     * @return paginated data
     */
    PageData<KnowledgeBaseDTO> getPageList(KnowledgeBaseDTO knowledgeBaseDTO, Integer page, Integer limit);

    /**
     * Get knowledge base details by ID.
     * 
     * @param id knowledge base ID
     * @return knowledge base details
     */
    KnowledgeBaseDTO getById(String id);

    /**
     * Create a knowledge base.
     * 
     * @param knowledgeBaseDTO knowledge base information
     * @return the created knowledge base
     */
    KnowledgeBaseDTO save(KnowledgeBaseDTO knowledgeBaseDTO);

    /**
     * Update a knowledge base.
     * 
     * @param knowledgeBaseDTO knowledge base information
     * @return the updated knowledge base
     */
    KnowledgeBaseDTO update(KnowledgeBaseDTO knowledgeBaseDTO);

    /**
     * Get a knowledge base by its ID.
     * 
     * @param datasetId knowledge base ID
     * @return knowledge base details
     */
    KnowledgeBaseDTO getByDatasetId(String datasetId);

    /**
     * Get knowledge bases by a collection of IDs.
     *
     * @param datasetIdList collection of knowledge base IDs
     * @return knowledge base details
     */
    List<KnowledgeBaseDTO> getByDatasetIdList(List<String> datasetIdList);

    /**
     * Delete a knowledge base by its ID.
     * 
     * @param datasetId knowledge base ID
     */
    void deleteByDatasetId(String datasetId);

    /**
     * Get RAG configuration.
     * 
     * @param ragModelId RAG model configuration ID
     * @return RAG configuration
     */
    Map<String, Object> getRAGConfig(String ragModelId);

    /**
     * Get the RAG configuration associated with a knowledge-base ID.
     * 
     * @param datasetId knowledge base ID
     * @return RAG configuration
     */
    Map<String, Object> getRAGConfigByDatasetId(String datasetId);

    /**
     * Get the list of RAG models.
     * 
     * @return list of RAG models
     */
    List<ModelBasicInfoDTO> getRAGModels();

    /**
     * Update knowledge base statistics (called back by the file service).
     * 
     * @param datasetId  knowledge base ID
     * @param docDelta   document count delta
     * @param chunkDelta chunk count delta
     * @param tokenDelta token count delta
     */
    void updateStatistics(String datasetId, Integer docDelta, Long chunkDelta, Long tokenDelta);
}
