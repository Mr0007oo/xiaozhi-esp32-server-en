package xiaozhi.modules.config.service;

import java.util.List;
import java.util.Map;

public interface ConfigService {
    /**
     * Get the server configuration
     *
     * @param isCache whether to use the cache
     * @return configuration information
     */
    Map<String, Object> getConfig(Boolean isCache);

    /**
     * Get the agent model configuration
     *
     * @param macAddress     MAC address
     * @param selectedModule models already instantiated by the client
     * @return model configuration
     */
    Map<String, Object> getAgentModels(String macAddress, Map<String, String> selectedModule);

    /**
     * Get agent replacement words
     *
     * @param macAddress device MAC address
     * @return replacement-word list, for example ["Template 1|Template 01", "Template 2|Template 02"]
     */
    List<String> getCorrectWords(String macAddress);
}
