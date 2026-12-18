package xiaozhi.modules.device.service;

import java.util.List;
import java.util.Map;

import xiaozhi.modules.device.entity.DeviceAddressBookEntity;

public interface DeviceAddressBookService {

    /**
     * Get the device contact list
     */
    List<DeviceAddressBookEntity> getAddressBookList(String macAddress);

    /**
     * Get all device contacts (for the global cache)
     */
    Map<String, Map<String, String>> getAllAddressBooks();

    /**
     * Update an alias
     */
    void updateAlias(String macAddress, String targetMac, String alias);

    /**
     * Update permissions
     */
    void updatePermission(String macAddress, String targetMac, Boolean hasPermission);

    /**
     * Add or update a contact record
     */
    void saveOrUpdate(String macAddress, String targetMac, String alias, Boolean hasPermission);

    /**
     * Refresh the contact cache
     */
    void refreshCache();

    /**
     * Initiate a call by nickname
     * @param callerMac caller's MAC address
     * @param nickname callee's nickname
     * @param isAnswer whether this is answer mode (skip the permission check)
     */
    Map<String, Object> callByNickname(String callerMac, String nickname, boolean isAnswer);

    /**
     * Delete contact records associated with devices in bulk
     */
    void deleteByMacAddresses(List<String> macAddresses);
}