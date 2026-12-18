package xiaozhi.modules.device.service;

import java.util.Date;
import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.device.dto.DeviceManualAddDTO;
import xiaozhi.modules.device.dto.DevicePageUserDTO;
import xiaozhi.modules.device.dto.DeviceReportReqDTO;
import xiaozhi.modules.device.dto.DeviceReportRespDTO;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.vo.UserShowDeviceListVO;

public interface DeviceService extends BaseService<DeviceEntity> {
    /**
     * Get device online data
     */
    String getDeviceOnlineData(String agentId);

    /**
     * Check whether the device is activated
     */
    DeviceReportRespDTO checkDeviceActive(String macAddress, String clientId,
            DeviceReportReqDTO deviceReport);

    /**
     * Get the device list for the specified user agent,
     */
    List<DeviceEntity> getUserDevices(Long userId, String agentId);

    /**
     * Get the device list for the specified user agent (with time zone handling),
     */
    List<UserShowDeviceListVO> getUserDeviceList(Long userId, String agentId);

    /**
     * Unbind a device
     */
    void unbindDevice(Long userId, String deviceId);

    /**
     * Activate a device
     */
    Boolean deviceActivation(String agentId, String activationCode);

    /**
     * Delete all devices belonging to this user
     * 
     * @param userId user ID
     */
    void deleteByUserId(Long userId);

    /**
     * Delete all devices associated with the specified agent
     * 
     * @param agentId agent ID
     */
    void deleteByAgentId(String agentId);

    /**
     * Get the number of devices for the specified user
     * 
     * @param userId user ID
     * @return device count
     */
    Long selectCountByUserId(Long userId);

    /**
     * Get all device information with pagination
     *
     * @param dto pagination and search parameters
     * @return paginated user list
     */
    PageData<UserShowDeviceListVO> page(DevicePageUserDTO dto);

    /**
     * Get device information by MAC address
     * 
     * @param macAddress MAC address
     * @return device information
     */
    DeviceEntity getDeviceByMacAddress(String macAddress);

    /**
     * Get device information by MAC address for the currently logged-in user
     * <p>
     * Returns null if the device does not exist or does not belong to the current user; callers do not need to check ownership again.
     *
     * @param macAddress MAC address
     * @return device information for the current user, or null if not found or unauthorized
     */
    DeviceEntity getOwnedDeviceByMacAddress(String macAddress);

    /**
     * Get the activation code by device ID
     * 
     * @param deviceId device ID
     * @return activation code
     */
    String geCodeByDeviceId(String deviceId);

    /**
     * Get the most recent connection time for devices assigned to this agent
     * 
     * @param agentId agent ID
     * @return most recent device connection time
     */
    Date getLatestLastConnectionTime(String agentId);

    /**
     * Add a device manually
     */
    void manualAddDevice(Long userId, DeviceManualAddDTO dto);

    /**
     * Update device connection information
     */
    void updateDeviceConnectionInfo(String agentId, String deviceId, String appVersion);

    /**
     * Generate a WebSocket authentication token
     *
     * @param clientId client ID
     * @param username username (usually deviceId)
     * @return authentication token string
     * @throws Exception exception thrown when generating the token
     */
    String generateWebSocketToken(String clientId, String username) throws Exception;

    /**
     * Search for devices by MAC address
     *
     * @param macAddress MAC address search keyword
     * @param userId     user ID
     * @return device list
     */
    List<DeviceEntity> searchDevicesByMacAddress(String macAddress, Long userId);

    /**
     * Get the device tool list
     */
    Object getDeviceTools(String deviceId);

    /**
     * Call a device tool
     */
    Object callDeviceTool(String deviceId, String toolName, Map<String, Object> arguments);

    }