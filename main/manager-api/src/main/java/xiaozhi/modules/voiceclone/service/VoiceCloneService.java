package xiaozhi.modules.voiceclone.service;

import java.util.List;
import java.util.Map;

import org.springframework.web.multipart.MultipartFile;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.voiceclone.dto.VoiceCloneDTO;
import xiaozhi.modules.voiceclone.dto.VoiceCloneResponseDTO;
import xiaozhi.modules.voiceclone.entity.VoiceCloneEntity;

/**
 * Voice clone management
 */
public interface VoiceCloneService extends BaseService<VoiceCloneEntity> {

    /**
     * Query with pagination
     */
    PageData<VoiceCloneEntity> page(Map<String, Object> params);

    /**
     * Save a voice clone
     */
    void save(VoiceCloneDTO dto);

    /**
     * Delete in bulk
     */
    void delete(String[] ids);

    /**
     * Get the user's voice clone list by user ID
     * 
     * @param userId user ID
     * @return voice clone list
     */
    List<VoiceCloneEntity> getByUserId(Long userId);

    /**
     * Get a paginated voice clone list with model and user names
     */
    PageData<VoiceCloneResponseDTO> pageWithNames(Map<String, Object> params);

    /**
     * Get voice clone information, including model and user names, by ID
     */
    VoiceCloneResponseDTO getByIdWithNames(String id);

    /**
     * Get the user's voice clone list with model names by user ID
     */
    List<VoiceCloneResponseDTO> getByUserIdWithNames(Long userId);

    /**
     * Upload an audio file
     */
    void uploadVoice(String id, MultipartFile voiceFile) throws Exception;

    /**
     * Update a voice clone name
     */
    void updateName(String id, String name);

    /**
     * Get audio data
     */
    byte[] getVoiceData(String id);

    /**
     * Clone a voice by calling the Volcengine voice replication training service
     * 
     * @param cloneId voice clone record ID
     */
    void cloneAudio(String cloneId);
}
