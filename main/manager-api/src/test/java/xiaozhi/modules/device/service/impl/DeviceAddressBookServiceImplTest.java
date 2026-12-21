package xiaozhi.modules.device.service.impl;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.mockStatic;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.Date;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;

import org.apache.ibatis.exceptions.TooManyResultsException;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.mockito.MockedStatic;

import xiaozhi.common.constant.Constant;
import xiaozhi.common.redis.RedisKeys;
import xiaozhi.common.redis.RedisUtils;
import xiaozhi.modules.device.dao.DeviceAddressBookDao;
import xiaozhi.modules.device.entity.DeviceAddressBookEntity;
import xiaozhi.modules.device.entity.DeviceEntity;
import xiaozhi.modules.device.service.DeviceService;
import xiaozhi.modules.sys.service.SysParamsService;

class DeviceAddressBookServiceImplTest {

    private static final String MAC = "00:11:22:33:44:55";
    private static final String OTHER_MAC = "00:11:22:33:44:66";
    private static final String THIRD_MAC = "00:11:22:33:44:77";
    // Two purely numeric MAC addresses do not differ after case normalization, so they cannot create a case-only duplicate pair
    private static final String HEX_MAC = "00:11:22:33:44:ab";

    @Test
    void newEntryUsesTheDedicatedAddressBookInsertMapping() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());

        service.saveOrUpdate(MAC, OTHER_MAC, "living-room", true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        DeviceAddressBookEntity entity = entityCaptor.getValue();
        assertEquals(MAC, entity.getMacAddress());
        assertEquals(OTHER_MAC, entity.getTargetMac());
        assertEquals("living-room", entity.getAlias());
        assertTrue(entity.getHasPermission());
        verify(addressBookDao, never()).insert(any(DeviceAddressBookEntity.class));
    }

    @Test
    void blankAliasOnUnregisteredTargetFallsBackToMacSuffix() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        when(deviceService.getOwnedDeviceByMacAddress(anyString())).thenReturn(null);

        service.saveOrUpdate(MAC, OTHER_MAC, null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        DeviceAddressBookEntity entity = entityCaptor.getValue();
        assertNotNull(entity.getAlias());
        assertEquals("Device ending in 66", entity.getAlias());
        assertTrue(entity.getHasPermission());
        verify(deviceService, never()).getOwnedDeviceByMacAddress(anyString());
    }

    @Test
    void blankAliasOnAnotherDeviceFallsBackToMacSuffixWithoutAskingTheDeviceTable() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        DeviceEntity registered = new DeviceEntity();
        registered.setMacAddress(OTHER_MAC);
        registered.setAlias(null);
        when(deviceService.getDeviceByMacAddress(OTHER_MAC)).thenReturn(registered);
        when(deviceService.getOwnedDeviceByMacAddress(OTHER_MAC)).thenReturn(registered);

        service.saveOrUpdate(MAC, OTHER_MAC, null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("Device ending in 66", entityCaptor.getValue().getAlias(),
                "A registered but unnamed device gets an empty name; cache refresh skips it, so the device can never be called");
        verify(deviceService, never()).getDeviceByMacAddress(anyString());
        verify(deviceService, never()).getOwnedDeviceByMacAddress(anyString());
    }

    @Test
    void blankAliasOnRegisteredTargetDoesNotTakeOverTheirNickname() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        DeviceEntity theirs = new DeviceEntity();
        theirs.setMacAddress(OTHER_MAC);
        theirs.setAlias("老王的音响");
        when(deviceService.getDeviceByMacAddress(OTHER_MAC)).thenReturn(theirs);
        when(deviceService.getOwnedDeviceByMacAddress(OTHER_MAC)).thenReturn(theirs);

        service.saveOrUpdate(MAC, OTHER_MAC, null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("Device ending in 66", entityCaptor.getValue().getAlias(),
                "The name assigned to the device in the control console is copied into the caller address book");
        verify(deviceService, never()).getDeviceByMacAddress(anyString());
        verify(deviceService, never()).getOwnedDeviceByMacAddress(anyString());
    }

    @Test
    void blankAliasOnOwnDeviceUsesTheNameFromItsOwnDeviceRow() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        DeviceEntity mine = new DeviceEntity();
        mine.setMacAddress(MAC);
        mine.setAlias("我的书房");
        when(deviceService.getOwnedDeviceByMacAddress(MAC)).thenReturn(mine);

        service.saveOrUpdate(MAC, MAC, null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("我的书房", entityCaptor.getValue().getAlias(),
                "Naming your own device uses the name already in its device record");
    }

    @Test
    void ownDeviceWithoutAliasInDeviceTableFallsBackToMacSuffix() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        DeviceEntity mine = new DeviceEntity();
        mine.setMacAddress(MAC);
        mine.setAlias(null);
        when(deviceService.getOwnedDeviceByMacAddress(MAC)).thenReturn(mine);

        service.saveOrUpdate(MAC, MAC, null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("Device ending in 55", entityCaptor.getValue().getAlias(),
                "The owner's device also has no name in the device table; an empty name makes cache refresh skip it");
    }

    @Test
    void duplicateDeviceRowsDifferingOnlyInCaseDoNotBreakNaming() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        // When the device table contains two case-only MAC rows, a lookup that allows only one result throws
        when(deviceService.getDeviceByMacAddress(anyString()))
                .thenThrow(new TooManyResultsException("selectOne encountered two case-only duplicate rows"));
        DeviceEntity first = new DeviceEntity();
        first.setMacAddress(MAC);
        first.setAlias("我的书房");
        when(deviceService.getOwnedDeviceByMacAddress(MAC)).thenReturn(first);

        assertDoesNotThrow(() -> service.saveOrUpdate(MAC, MAC, null, true),
                "With case-only duplicate MAC rows, name resolution must not break the whole API");

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("我的书房", entityCaptor.getValue().getAlias(),
                "When duplicate rows collide, use the name from the first row by id");
    }

    @Test
    void ownDeviceIsRecognizedWhateverCaseTheAddressIsWrittenIn() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        DeviceEntity mine = new DeviceEntity();
        mine.setMacAddress(HEX_MAC);
        mine.setAlias("我的书房");
        when(deviceService.getOwnedDeviceByMacAddress(HEX_MAC)).thenReturn(mine);

        service.saveOrUpdate(HEX_MAC, HEX_MAC.toUpperCase(), null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("我的书房", entityCaptor.getValue().getAlias(),
                "The same address written with different case is mistaken for another user's device");
    }

    @Test
    void explicitAliasIsKeptAsIs() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());

        service.saveOrUpdate(MAC, OTHER_MAC, "客厅", true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("客厅", entityCaptor.getValue().getAlias(),
                "Naming another person's device is the address-book feature's purpose and must not be overwritten by fallback logic");
        verify(deviceService, never()).getDeviceByMacAddress(anyString());
        verify(deviceService, never()).getOwnedDeviceByMacAddress(anyString());
    }

    @Test
    void blankAliasOnUnregisteredTargetDoesNotBlowUp() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        when(deviceService.getOwnedDeviceByMacAddress(anyString())).thenReturn(null);

        assertDoesNotThrow(() -> service.saveOrUpdate(MAC, OTHER_MAC, null, true),
                "The API must return normally when the target device is unregistered");

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("Device ending in 66", entityCaptor.getValue().getAlias());
    }

    @Test
    void refreshCacheKeepsEntriesWhoseAliasWasNeverFilledIn() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        when(addressBookDao.selectList(null)).thenReturn(List.of(row(MAC, OTHER_MAC, null)));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        service.refreshCache();

        Map<String, String> book = cachedBook(service, redisUtils).get(MAC);
        assertNotNull(book, "The entire record is skipped for an empty alias, so this device can no longer be called");
        assertEquals(OTHER_MAC + "|1", book.get("Device ending in 66"));
    }

    @Test
    void refreshCacheDisambiguatesTwoEntriesSharingAnAlias() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        when(addressBookDao.selectList(null)).thenReturn(List.of(
                row(MAC, OTHER_MAC, "客厅"),
                row(MAC, THIRD_MAC, "客厅")));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        service.refreshCache();

        Map<String, String> book = cachedBook(service, redisUtils).get(MAC);
        assertEquals(2, book.size(), "Only one of the two devices with the same name remains: " + book);
        assertEquals(OTHER_MAC + "|1", book.get("客厅"));
        assertEquals(THIRD_MAC + "|1", book.get("客厅1"));
    }

    @Test
    void refreshCacheGivesTheSameResultWhateverOrderRowsComeBackIn() {
        DeviceAddressBookEntity first = row(MAC, OTHER_MAC, "客厅");
        DeviceAddressBookEntity second = row(MAC, THIRD_MAC, "客厅");

        Map<String, String> inOrder = refreshAndRead(List.of(first, second));
        Map<String, String> reversed = refreshAndRead(List.of(second, first));

        assertEquals(inOrder, reversed, "Refreshing the same data in a different order must not change cached aliases");
    }

    /**
     * The database can contain two owner rows differing only by case. The table uses utf8mb4_0900_ai_CI,
     * and the (mac_address, target_mac) primary key is case-insensitive, but different targets do not collide.
     * These rows belong to the same person, so names and cache entries must be grouped in lowercase.
     */
    @Test
    void ownersDifferingOnlyInCaseShareOneBook() {
        String upper = HEX_MAC.toUpperCase();
        assertNotEquals(HEX_MAC, upper, "This case must genuinely create a case difference to be effective");

        Map<String, Map<String, String>> books = refreshAndReadAll(List.of(
                row(upper, OTHER_MAC, "客厅"),
                row(HEX_MAC, THIRD_MAC, "客厅")));

        Map<String, String> book = books.get(HEX_MAC);
        assertNotNull(book, "The same person must not be counted twice: " + books.keySet());
        assertEquals(2, book.size(), "Both devices must remain in the cache: " + book);
        assertEquals(OTHER_MAC + "|1", book.get("客厅"));
        assertEquals(THIRD_MAC + "|1", book.get("客厅1"));
        assertEquals(1, books.size(), "Addresses with two capitalization forms are split into two address books: " + books.keySet());
    }

    @Test
    void listAndCacheAgreeWhenOwnersDifferOnlyInCase() {
        String upper = HEX_MAC.toUpperCase();
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        when(addressBookDao.getAddressBookList(upper)).thenReturn(new ArrayList<>(List.of(
                row(upper, OTHER_MAC, "客厅"), row(HEX_MAC, THIRD_MAC, "客厅"))));
        when(addressBookDao.selectList(null)).thenReturn(List.of(
                row(upper, OTHER_MAC, "客厅"), row(HEX_MAC, THIRD_MAC, "客厅")));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        Map<String, String> shownToConsole = namesByTargetMac(service.getAddressBookList(upper));
        assertEquals(2, shownToConsole.size(),
                "The API groups by original values, so two devices of the same person appear as one in the UI: " + shownToConsole);

        service.refreshCache();
        Map<String, String> callableNames = new HashMap<>();
        cachedBook(service, redisUtils).get(HEX_MAC)
                .forEach((name, macAndPerm) -> callableNames.put(name, macAndPerm.split("\\|")[0]));

        assertEquals(shownToConsole, callableNames,
                "The API groups by original value while cache groups by lowercase, so a name shown in the UI may call a different device");
    }

    @Test
    void nameAssignmentDoesNotDependOnWhichSpellingOfTheOwnerCameBack() {
        String upper = HEX_MAC.toUpperCase();
        Map<String, String> expected = Map.of("客厅", OTHER_MAC + "|1", "客厅1", THIRD_MAC + "|1");

        Map<String, String> lowerFirst = refreshAndRead(HEX_MAC, List.of(
                row(HEX_MAC, OTHER_MAC, "客厅"), row(upper, THIRD_MAC, "客厅")));
        Map<String, String> upperFirst = refreshAndRead(HEX_MAC, List.of(
                row(upper, THIRD_MAC, "客厅"), row(HEX_MAC, OTHER_MAC, "客厅")));

        assertEquals(expected, lowerFirst,
                "The name for the same person depends on which database form is returned first, changing after every refresh");
        assertEquals(expected, upperFirst, "Reversing the order must produce the same result: " + upperFirst);
    }

    @SuppressWarnings("unchecked")
    private Map<String, Map<String, String>> refreshAndReadAll(List<DeviceAddressBookEntity> rows) {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        when(addressBookDao.selectList(null)).thenReturn(rows);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        service.refreshCache();

        return cachedBook(service, redisUtils);
    }

    private Map<String, String> refreshAndRead(List<DeviceAddressBookEntity> rows) {
        return refreshAndRead(MAC, rows);
    }

    private Map<String, String> refreshAndRead(String owner, List<DeviceAddressBookEntity> rows) {
        return refreshAndReadAll(rows).get(owner);
    }

    @SuppressWarnings("unchecked")
    private Map<String, Map<String, String>> cachedBook(DeviceAddressBookServiceImpl service, RedisUtils redisUtils) {
        ArgumentCaptor<Object> captor = ArgumentCaptor.forClass(Object.class);
        verify(redisUtils).set(eq(RedisKeys.getAddressBookKey()), captor.capture());
        return (Map<String, Map<String, String>>) captor.getValue();
    }

    private DeviceAddressBookEntity row(String macAddress, String targetMac, String alias) {
        return row(macAddress, targetMac, alias, Boolean.TRUE);
    }

    private DeviceAddressBookEntity row(String macAddress, String targetMac, String alias, Boolean hasPermission) {
        DeviceAddressBookEntity entity = new DeviceAddressBookEntity();
        entity.setMacAddress(macAddress);
        entity.setTargetMac(targetMac);
        entity.setAlias(alias);
        entity.setHasPermission(hasPermission);
        return entity;
    }

    @Test
    void listAndCacheHandOutTheSameNameForCollidingEntries() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        // Each of two DAO calls gets new rows: name resolution writes back into entities, so sharing the rows means the second pass sees already-computed names
        // Use mutable lists, matching actual MyBatis returns, so sorting cannot fail before the assertions run
        when(addressBookDao.getAddressBookList(MAC)).thenReturn(
                new ArrayList<>(List.of(row(MAC, OTHER_MAC, "客厅"), row(MAC, THIRD_MAC, "客厅"))));
        when(addressBookDao.selectList(null)).thenReturn(List.of(
                row(MAC, OTHER_MAC, "客厅"), row(MAC, THIRD_MAC, "客厅")));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        Map<String, String> shownToConsole = namesByTargetMac(service.getAddressBookList(MAC));
        service.refreshCache();
        Map<String, String> callableNames = new HashMap<>();
        cachedBook(service, redisUtils).get(MAC)
                .forEach((name, macAndPerm) -> callableNames.put(name, macAndPerm.split("\\|")[0]));

        assertEquals(callableNames, shownToConsole,
                "The API and cache return different names, so calling a name shown in the UI does not reach the same device");
    }

    @Test
    void theCallableEntryKeepsThePlainNameWhenTwoCollide() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        // OTHER_MAC has the earlier target_mac, so the unauthorized row takes the original name first
        when(addressBookDao.selectList(null)).thenReturn(List.of(
                row(MAC, OTHER_MAC, "客厅", Boolean.FALSE),
                row(MAC, THIRD_MAC, "客厅", Boolean.TRUE)));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        service.refreshCache();

        Map<String, String> book = cachedBook(service, redisUtils).get(MAC);
        assertEquals(THIRD_MAC + "|1", book.get("客厅"),
                "The callable device is moved to a suffixed name, and selecting the name shown in the UI results in a permission error");
        assertEquals(OTHER_MAC + "|0", book.get("客厅1"));
    }

    @Test
    void listFillsInBlankAliasesSoTheConsoleShowsWhatCanBeCalled() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        when(addressBookDao.getAddressBookList(MAC)).thenReturn(new ArrayList<>(List.of(row(MAC, OTHER_MAC, null))));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        List<DeviceAddressBookEntity> rows = service.getAddressBookList(MAC);

        assertEquals("Device ending in 66", rows.get(0).getAlias(),
                "Returning an empty alias as-is makes the UI fall back to the device name, but calling that name cannot find the alias");
    }

    @Test
    void anUppercaseMacGetsTheSameNameWhicheverPathAddsItToTheBook() {
        // Fallback names are calculated once on storage and then reused consistently in the API and cache
        // They are the same string; without lowercase normalization, the same address produces two names across the two paths,
        // Calling a name shown in the UI does not reach the device just stored
        //
        // Runtime side: saveOrUpdate receives the address exactly as provided by the DTO without case normalization
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        when(addressBookDao.selectOne(any())).thenReturn(null);
        when(addressBookDao.selectList(null)).thenReturn(List.of());
        when(deviceService.getOwnedDeviceByMacAddress(anyString())).thenReturn(null);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, mock(SysParamsService.class));

        service.saveOrUpdate(MAC, "ff:ee:dd:cc:bb:AB", null, true);

        ArgumentCaptor<DeviceAddressBookEntity> entityCaptor = ArgumentCaptor.forClass(DeviceAddressBookEntity.class);
        verify(addressBookDao).insertAddressBook(entityCaptor.capture());
        assertEquals("Device ending in ab", entityCaptor.getValue().getAlias(),
                "MAC addresses are case-insensitive; the final two characters must also be lowercased or API and call names will differ");
    }

    /**
     * Sort the API by recently modified entries first
     *
     * <p>
     * The control-console Vue code merges aliases into allDevices by targetMac, discarding API order.
     * This no longer affects the console; the test pins this contract in case the unused code is removed later.
     * the test will fail instead of silently changing API return order
     */
    @Test
    void listPutsTheMostRecentlyTouchedEntryFirst() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceAddressBookEntity older = row(MAC, OTHER_MAC, "客厅");
        older.setUpdateDate(new Date(1767321840000L));
        DeviceAddressBookEntity newer = row(MAC, THIRD_MAC, "书房");
        newer.setUpdateDate(new Date(1778000000000L));
        DeviceAddressBookEntity neverTouched = row(MAC, "00:11:22:33:44:88", "阳台");
        when(addressBookDao.getAddressBookList(MAC)).thenReturn(
                new ArrayList<>(List.of(older, neverTouched, newer)));
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, mock(DeviceService.class), mock(SysParamsService.class));

        List<DeviceAddressBookEntity> rows = service.getAddressBookList(MAC);

        assertEquals(List.of("书房", "客厅", "阳台"), rows.stream().map(DeviceAddressBookEntity::getAlias).toList(),
                "Recently modified entries should come first, untouched entries last");
    }


    private Map<String, String> namesByTargetMac(List<DeviceAddressBookEntity> rows) {
        Map<String, String> byAlias = new HashMap<>();
        for (DeviceAddressBookEntity row : rows) {
            byAlias.put(row.getAlias(), row.getTargetMac());
        }
        return byAlias;
    }

    @Test
    void callByNicknameFallsBackToMacSuffixWhenCallerHasNoAlias() {
        DeviceAddressBookDao addressBookDao = mock(DeviceAddressBookDao.class);
        RedisUtils redisUtils = mock(RedisUtils.class);
        DeviceService deviceService = mock(DeviceService.class);
        SysParamsService sysParamsService = mock(SysParamsService.class);
        DeviceAddressBookServiceImpl service = new DeviceAddressBookServiceImpl(
                addressBookDao, redisUtils, deviceService, sysParamsService);

        Map<String, Map<String, String>> books = new HashMap<>();
        Map<String, String> callerBook = new HashMap<>();
        callerBook.put("office", OTHER_MAC + "|1");
        books.put(MAC, callerBook);
        when(redisUtils.get(RedisKeys.getAddressBookKey())).thenReturn(books);
        when(deviceService.getDeviceByMacAddress(MAC)).thenReturn(null);
        when(sysParamsService.getValue("server.mqtt_manager_api", true)).thenReturn("127.0.0.1:1883");
        when(sysParamsService.getValue(Constant.SERVER_MQTT_SECRET, true)).thenReturn("gateway-key");

        // The gateway makes a real HTTP call; stub it or the test sends a request to 127.0.0.1:1883
        AtomicReference<String> sentUrl = new AtomicReference<>();
        AtomicReference<String> sentBody = new AtomicReference<>();
        Map<String, Object> result;
        try (MockedStatic<MqttGatewayAuthorization> gateway = mockStatic(MqttGatewayAuthorization.class)) {
            gateway.when(() -> MqttGatewayAuthorization.postJson(
                            anyString(), anyString(), anyString(), any(), anyInt()))
                    .thenAnswer(invocation -> {
                        sentUrl.set(invocation.getArgument(0));
                        sentBody.set(invocation.getArgument(1));
                        return "{\"status\":\"success\",\"message\":\"ok\"}";
                    });
            result = service.callByNickname(MAC, "office", false);
        }

        assertEquals("success", result.get("status"));
        assertEquals("http://127.0.0.1:1883/api/call/request", sentUrl.get());
        assertTrue(sentBody.get().contains("Device ending in 55"),
                "Fall back to the final-digits name when the caller is unregistered and unnamed: " + sentBody.get());
    }
}
