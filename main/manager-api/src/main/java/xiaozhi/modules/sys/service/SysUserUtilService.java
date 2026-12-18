package xiaozhi.modules.sys.service;


import java.util.function.Consumer;

/**
 * System user utility to avoid circular dependencies with the user module.
 * For example, users need to retrieve their devices, while devices need to retrieve each device owner's username.
 * @author zjy
 * @since 2025-4-2
 */
public interface SysUserUtilService {
    /**
     * Set the username
     * @param userId user ID
     * @param setter setter method
     */
    void assignUsername( Long userId, Consumer<String> setter);
}
