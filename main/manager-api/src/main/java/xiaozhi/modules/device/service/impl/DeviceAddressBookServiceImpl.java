package xiaozhi.modules.device.service.impl;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

import org.apache.commons.lang3.StringUtils;
import org.springframework.context.annotation.Lazy;
import org.springframework.stereotype.Service;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;

import cn.hutool.json.JSONUtil;
import xiaozhi.common.constant.Constant;
import xiaozhi.common.redis.RedisKeys;
import xiaozhi.common.redis.RedisUtils;
import xiaozhi.modules.device.dao.DeviceAddressBookDao;
import xiaozhi.modules.device.entity.DeviceAddressBookEntity;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceAddressBookService;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.sys.service.SysParamsService;

@Service
public class DeviceAddressBookServiceImpl implements DeviceAddressBookService {

    private final DeviceAddressBookDao deviceAddressBookDao;
    private final RedisUtils redisUtils;
    private final DeviceService deviceService;
    private final SysParamsService sysParamsService;

    public DeviceAddressBookServiceImpl(DeviceAddressBookDao deviceAddressBookDao, RedisUtils redisUtils,
            @Lazy DeviceService deviceService, SysParamsService sysParamsService) {
        this.deviceAddressBookDao = deviceAddressBookDao;
        this.redisUtils = redisUtils;
        this.deviceService = deviceService;
        this.sysParamsService = sysParamsService;
    }

    @Override
    public List<DeviceAddressBookEntity> getAddressBookList(String macAddress) {
        List<DeviceAddressBookEntity> rows = assignUniqueAliases(deviceAddressBookDao.getAddressBookList(macAddress));
        // Names were assigned in a fixed order; restore the list with recently updated entries first for the frontend.
        rows.sort(Comparator
                .comparing(DeviceAddressBookEntity::getUpdateDate, Comparator.nullsLast(Comparator.reverseOrder())));
        return rows;
    }

    @Override
    @SuppressWarnings("unchecked")
    public Map<String, Map<String, String>> getAllAddressBooks() {
        Object cached = redisUtils.get(RedisKeys.getAddressBookKey());
        if (cached != null) {
            return (Map<String, Map<String, String>>) cached;
        }
        refreshCache();
        return (Map<String, Map<String, String>>) redisUtils.get(RedisKeys.getAddressBookKey());
    }

    @Override
    public Map<String, Object> callByNickname(String callerMac, String nickname, boolean isAnswer) {
        Map<String, Map<String, String>> allBooks = getAllAddressBooks();

        if (isAnswer) {
            return postToMqtt("/api/call/accept", Map.of("mac", callerMac), "Answer");
        }

        // Outgoing call mode
        Map<String, String> callerBook = allBooks.get(bookKey(callerMac));
        if (callerBook == null) {
            return errorResult("No device found with the alias '" + nickname + "'");
        }
        String targetMacWithPerm = callerBook.get(nickname);
        if (targetMacWithPerm == null) {
            return errorResult("No device found with the alias '" + nickname + "'");
        }
        String[] parts = targetMacWithPerm.split("\\|");
        String targetMac = parts[0];
        boolean hasPermission = parts.length > 1 && "1".equals(parts[1]);

        if (!hasPermission) {
            return errorResult("Call failed: you do not have permission to call this device");
        }

        // Get the name the target device uses for the caller
        Map<String, String> targetBook = allBooks.get(bookKey(targetMac));
        String callerNickname = null;
        if (targetBook != null) {
            callerNickname = targetBook.get(bookKey(callerMac));
        }
        if (StringUtils.isBlank(callerNickname)) {
            // The caller's display name comes from the device table entry for the caller's own device, not the other party's.
            // The target's name for the caller was already retrieved from targetBook above.
            // Product behavior follows caller ID, so the address-book restriction against copying another user's private alias does not apply here.
            // This endpoint has no logged-in user context, so ownership-checked lookups return nothing; use a lookup without ownership validation.
            DeviceEntity callerDevice = deviceService.getDeviceByMacAddress(callerMac);
            if (callerDevice != null) {
                callerNickname = callerDevice.getAlias();
            }
            if (StringUtils.isBlank(callerNickname)) {
                callerNickname = formatMacAsDeviceName(callerMac);
            }
        }

        return postToMqtt("/api/call/request",
                Map.of("caller_mac", callerMac, "target_mac", targetMac, "caller_nickname", callerNickname),
                "Call");
    }

    @Override
    public void refreshCache() {
        Map<String, Map<String, String>> result = new HashMap<>();
        List<DeviceAddressBookEntity> allRecords = assignUniqueAliases(deviceAddressBookDao.selectList(null));
        Map<String, String> reverseMap = new HashMap<>();

        for (DeviceAddressBookEntity entity : allRecords) {
            String macA = bookKey(entity.getMacAddress());
            String macB = bookKey(entity.getTargetMac());

            // Build the forward mapping: A's mapping for B, nickname -> macB|permission
            Map<String, String> book = result.computeIfAbsent(macA, k -> new HashMap<>());
            String permStr = (Boolean.TRUE.equals(entity.getHasPermission())) ? "1" : "0";
            book.put(entity.getAlias(), macB + "|" + permStr);

            // Build the reverse record to find B's name for A; use the same deduplicated name so both sides match
            reverseMap.put(macB + ":" + macA, entity.getAlias());
        }

        // Build the reverse mapping: B's mapping for A, macA -> nickname
        for (DeviceAddressBookEntity entity : allRecords) {
            String macA = bookKey(entity.getMacAddress());
            String macB = bookKey(entity.getTargetMac());
            String aliasBtoA = reverseMap.get(macA + ":" + macB);
            if (aliasBtoA != null && !aliasBtoA.isEmpty()) {
                result.computeIfAbsent(macB, k -> new HashMap<>());
                result.get(macB).put(macA, aliasBtoA);
            }
        }

        redisUtils.set(RedisKeys.getAddressBookKey(), result);
    }

    /**
     * Assign a unique alias to each row and return a new sorted list with aliases set
     *
     * A nickname is an index in a person's contact list. Later entries with duplicate names overwrite earlier ones, so calling by nickname could reach the wrong device.
     * Duplicate names already exist in the database: fallback aliases based on the last digits have only 256 possible values, so collisions can occur even in a contact list with a dozen unnamed entries.
     * Both display and calling must use this same list; otherwise the name shown in the frontend may not match the name used for calling.
     * Do not modify the input list: it was just retrieved by the DAO, and callers still need its original ordering.
     */
    private List<DeviceAddressBookEntity> assignUniqueAliases(List<DeviceAddressBookEntity> rows) {
        // Assignment of the original name depends on ordering, but selectList has no ORDER BY and its result order is not guaranteed.
        // Sorting ensures the same data produces the same names each time, so the cache remains stable.
        // Sort by normalized address so different representations of the same address are grouped together,
        // then use the next two comparators to establish order. target_mac is unique within one contact list (by primary key),
        // so these three keys fully determine the order instead of relying on database result order.
        List<DeviceAddressBookEntity> ordered = new ArrayList<>(rows);
        ordered.sort(Comparator
                .comparing((DeviceAddressBookEntity row) -> bookKey(row.getMacAddress()),
                        Comparator.nullsFirst(Comparator.naturalOrder()))
                // Sort by permission before address so that, in a name collision, the device allowed to call the user gets the original name.
                // If permission is sorted later, it has no effect: when the addresses differ, address order decides which entry comes first.
                // The entry without permission would still claim the original name, so calling the name shown in the frontend would select it
                // and only report a permission error, making the call impossible.
                .thenComparing(DeviceAddressBookEntity::getHasPermission,
                        Comparator.nullsLast(Comparator.reverseOrder()))
                .thenComparing(DeviceAddressBookEntity::getTargetMac, Comparator.nullsFirst(Comparator.naturalOrder())));

        Map<String, Set<String>> takenByOwner = new HashMap<>();
        for (DeviceAddressBookEntity row : ordered) {
            // alias defaults to empty when the table is created, so an unnamed device is normal, not an error.
            // Add a fallback alias based on the last digits; skipping the row would still return success but make the device unreachable by calls.
            String alias = StringUtils.isBlank(row.getAlias())
                    ? formatMacAsDeviceName(row.getTargetMac())
                    : row.getAlias();

            // Use the same suffix format as generateUniqueAlias to avoid inconsistent naming rules.
            Set<String> taken = takenByOwner.computeIfAbsent(bookKey(row.getMacAddress()), k -> new HashSet<>());
            String uniqueAlias = alias;
            int suffix = 1;
            while (taken.contains(uniqueAlias)) {
                uniqueAlias = alias + suffix++;
            }
            taken.add(uniqueAlias);
            row.setAlias(uniqueAlias);
        }
        return ordered;
    }

    @Override
    public void updateAlias(String macAddress, String targetMac, String alias) {
        String finalAlias = generateUniqueAlias(macAddress, targetMac, alias);
        deviceAddressBookDao.updateAlias(macAddress, targetMac, finalAlias);
        refreshCache();
    }

    @Override
    public void updatePermission(String macAddress, String targetMac, Boolean hasPermission) {
        deviceAddressBookDao.updatePermission(macAddress, targetMac, hasPermission);
        refreshCache();
    }

    @Override
    public void saveOrUpdate(String macAddress, String targetMac, String alias, Boolean hasPermission) {
        QueryWrapper<DeviceAddressBookEntity> wrapper = new QueryWrapper<>();
        wrapper.eq("mac_address", macAddress).eq("target_mac", targetMac);
        DeviceAddressBookEntity record = deviceAddressBookDao.selectOne(wrapper);
        if (record == null) {
            DeviceAddressBookEntity entity = new DeviceAddressBookEntity();
            entity.setMacAddress(macAddress);
            entity.setTargetMac(targetMac);
            // If the caller has not set a name, fall back to an alias based on the last digits. A name assigned to the other party's device in the control console is their private information.
            // Copying it into the caller's contacts would expose another user's nickname, so never get another person's device name from the device table.
            if (StringUtils.isBlank(alias)) {
                // Use the device table name only when naming the caller's own device; that name belongs to the caller.
                if (isOwnDevice(macAddress, targetMac)) {
                    // Use the ownership-checked lookup. The device table may contain two rows whose MAC addresses differ only by case.
                    // A lookup that expects a single result would throw TooManyResultsException on such data and break the entire save endpoint;
                    // retrieve the first row by ID to avoid an exception when duplicates exist.
                    DeviceEntity ownDevice = deviceService.getOwnedDeviceByMacAddress(macAddress);
                    if (ownDevice != null && StringUtils.isNotBlank(ownDevice.getAlias())) {
                        alias = ownDevice.getAlias();
                    }
                }
                // A registered device with no user-assigned name has a null alias by default; this is normal, not an error.
                // Storing null here would cause the cache refresh to skip the entire row.
                // The endpoint would still return success, but the device could never be called.
                if (StringUtils.isBlank(alias)) {
                    alias = formatMacAsDeviceName(targetMac);
                }
            }
            // Check for duplicate names
            alias = generateUniqueAlias(macAddress, targetMac, alias);
            entity.setAlias(alias);
            entity.setHasPermission(hasPermission);
            deviceAddressBookDao.insertAddressBook(entity);
        } else {
            if (alias != null) {
                updateAlias(macAddress, targetMac, alias);
            }
            if (hasPermission != null) {
                deviceAddressBookDao.updatePermission(macAddress, targetMac, hasPermission);
            }
        }
        refreshCache();
    }

    @Override
    public void deleteByMacAddresses(List<String> macAddresses) {
        if (macAddresses == null || macAddresses.isEmpty()) {
            return;
        }
        deviceAddressBookDao.deleteByMacAddresses(macAddresses);
        refreshCache();
    }

    private Map<String, Object> errorResult(String message) {
        Map<String, Object> result = new HashMap<>();
        result.put("status", "error");
        result.put("message", message);
        return result;
    }

    private Map<String, Object> postToMqtt(String path, Map<String, Object> body, String action) {
        Map<String, Object> result = new HashMap<>();
        result.put("status", "error");

        String mqttGatewayUrl = sysParamsService.getValue("server.mqtt_manager_api", true);
        String mqttSignatureKey = sysParamsService.getValue(Constant.SERVER_MQTT_SECRET, true);

        if (StringUtils.isBlank(mqttGatewayUrl) || "null".equals(mqttGatewayUrl)
                || MqttGatewayAuthorization.isMissingSignatureKey(mqttSignatureKey)) {
            result.put("message", action + " failed: gateway configuration is missing");
            return result;
        }

        try {
            String url = "http://" + mqttGatewayUrl + path;
            String response = MqttGatewayAuthorization.postJson(
                    url,
                    JSONUtil.toJsonStr(body),
                    mqttSignatureKey,
                    Instant.now(),
                    5000);

            if (StringUtils.isNotBlank(response)) {
                Map<String, Object> gwResult = JSONUtil.parseObj(response);
                result.put("status", gwResult.get("status"));
                result.put("message", gwResult.get("message"));
            }
            return result;
        } catch (Exception e) {
            result.put("message", action + " failed. Please try again later.");
            return result;
        }
    }

    /**
     * Normalize an address for use as the owner key in contacts
     *
     * <p>
     * Cache writes, cache lookups, and alias generation all group by this value, so they must use the same normalization.
     * Otherwise, two rows for the same person may be treated as different people and assigned the same alias; when written to the same contact list, the later row overwrites the earlier one and a device disappears from the cache.
     * This data can occur in the database: the table uses utf8mb4_0900_ai_ci and the (mac_address, target_mac) primary key is case-insensitive,
     * so two rows with owner addresses differing only by case but different targets do not conflict.
     */
    private static String bookKey(String macAddress) {
        return macAddress == null ? null : macAddress.toLowerCase();
    }

    /**
     * Check whether the target device belongs to the caller
     *
     * <p>
     * MAC addresses are case-insensitive; normalize using the contact key before comparing to stay consistent with other comparisons.
     */
    private static boolean isOwnDevice(String macAddress, String targetMac) {
        return bookKey(macAddress) != null && bookKey(macAddress).equals(bookKey(targetMac));
    }

    private String formatMacAsDeviceName(String mac) {
        if (StringUtils.isBlank(mac) || mac.length() < 2) {
            return mac;
        }
        // MAC addresses are case-insensitive, and lowercase values are used for database writes and lookups.
        // Normalize to lowercase here too; otherwise the same address could get different aliases in two code paths,
        // and the name shown in the control console would not reach the intended device.
        String lastTwo = mac.substring(mac.length() - 2).toLowerCase();
        return "Device ending in " + lastTwo;
    }

    private String generateUniqueAlias(String macAddress, String targetMac, String alias) {
        QueryWrapper<DeviceAddressBookEntity> wrapper = new QueryWrapper<>();
        wrapper.eq("mac_address", macAddress);
        List<DeviceAddressBookEntity> existing = deviceAddressBookDao.selectList(wrapper);
        List<String> existNames = existing.stream()
                .map(DeviceAddressBookEntity::getAlias)
                .filter(a -> a != null && !a.isEmpty())
                .collect(Collectors.toList());
        if (!existNames.contains(alias)) {
            return alias;
        }
        int suffix = 1;
        String newAlias;
        while (existNames.contains(newAlias = alias + suffix)) {
            suffix++;
        }
        return newAlias;
    }
}
