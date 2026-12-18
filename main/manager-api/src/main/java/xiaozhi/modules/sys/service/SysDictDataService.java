package xiaozhi.modules.sys.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.sys.dto.SysDictDataDTO;
import xiaozhi.modules.sys.entity.SysDictDataEntity;
import xiaozhi.modules.sys.vo.SysDictDataItem;
import xiaozhi.modules.sys.vo.SysDictDataVO;

/**
 * Data dictionary
 */
public interface SysDictDataService extends BaseService<SysDictDataEntity> {

    /**
     * Query dictionary data with pagination
     *
     * @param params query parameters, including pagination and filter criteria
     * @return paginated dictionary data
     */
    PageData<SysDictDataVO> page(Map<String, Object> params);

    /**
     * Get a dictionary data entity by ID
     *
     * @param id unique identifier of the dictionary data entity
     * @return dictionary data entity details
     */
    SysDictDataVO get(Long id);

    /**
     * Save a new dictionary data item
     *
     * @param dto data transfer object for saving a dictionary data item
     */
    void save(SysDictDataDTO dto);

    /**
     * Update a dictionary data item
     *
     * @param dto data transfer object for updating a dictionary data item
     */
    void update(SysDictDataDTO dto);

    /**
     * Delete a dictionary data item
     *
     * @param ids array of dictionary data item IDs to delete
     */
    void delete(Long[] ids);

    /**
     * Delete dictionary data by dictionary type ID
     *
     * @param dictTypeId dictionary type ID
     */
    void deleteByTypeId(Long dictTypeId);

    /**
     * Get the dictionary data list by dictionary type
     *
     * @param dictType dictionary type
     * @return dictionary data list
     */
    List<SysDictDataItem> getDictDataByType(String dictType);

}