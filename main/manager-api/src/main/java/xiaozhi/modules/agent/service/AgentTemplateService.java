package xiaozhi.modules.agent.service;

import com.baomidou.mybatisplus.extension.repository.IRepository;

import xiaozhi.modules.agent.entity.AgentTemplateEntity;

/**
 * @author chenerlei
 * @description Database operations for the ai_agent_template table (agent configuration templates)
 * @createDate 2025-03-22 11:48:18
 */
public interface AgentTemplateService extends IRepository<AgentTemplateEntity> {

    /**
     * Get the default template
     * 
     * @return default template entity
     */
    AgentTemplateEntity getDefaultTemplate();

    /**
     * Update the model ID in the default template
     * 
     * @param modelType model type
     * @param modelId   model ID
     */
    void updateDefaultTemplateModelId(String modelType, String modelId);

    /**
     * Reorder the remaining templates after deleting a template
     * 
     * @param deletedSort sort order of the deleted template
     */
    void reorderTemplatesAfterDelete(Integer deletedSort);

    /**
     * Get the next available sort order (the smallest unused value)
     * 
     * @return next available sort order
     */
    Integer getNextAvailableSort();
}
