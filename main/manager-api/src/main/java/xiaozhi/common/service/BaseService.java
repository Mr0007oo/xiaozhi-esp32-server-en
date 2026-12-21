package xiaozhi.common.service;

import java.io.Serializable;
import java.util.Collection;

import com.baomidou.mybatisplus.core.conditions.Wrapper;

/**
 * Base service interface; all service interfaces must extend this interface
 * Copyright (c) Renren Open Source. All rights reserved.
 * Website: https://www.renren.io
 */
public interface BaseService<T> {
    Class<T> currentModelClass();

    /**
     * <p>
     * Insert a record, selecting fields according to the insert strategy
     * </p>
     *
     * @param entity entity
     */
    boolean insert(T entity);

    /**
     * <p>
     * Insert a batch. This method does not support Oracle or SQL Server.
     * </p>
     *
     * @param entityList collection of entities
     */
    boolean insertBatch(Collection<T> entityList);

    /**
     * <p>
     * Insert a batch. This method does not support Oracle or SQL Server.
     * </p>
     *
     * @param entityList collection of entities
     * @param batchSize  batch size
     */
    boolean insertBatch(Collection<T> entityList, int batchSize);

    /**
     * <p>
     * Update a record by ID
     * </p>
     *
     * @param entity entity
     */
    boolean updateById(T entity);

    /**
     * <p>
     * Update records using the whereEntity conditions
     * </p>
     *
     * @param entity        entity
     * @param updateWrapper wrapper for entity update operations
     *                      {@link com.baomidou.mybatisplus.core.conditions.update.UpdateWrapper}
     */
    boolean update(T entity, Wrapper<T> updateWrapper);

    /**
     * <p>
     * Update a batch of records by ID
     * </p>
     *
     * @param entityList collection of entities
     */
    boolean updateBatchById(Collection<T> entityList);

    /**
     * <p>
     * Update a batch of records by ID
     * </p>
     *
     * @param entityList collection of entities
     * @param batchSize  batch size
     */
    boolean updateBatchById(Collection<T> entityList, int batchSize);

    /**
     * <p>
     * Find a record by ID
     * </p>
     *
     * @param id primary key
     */
    T selectById(Serializable id);

    /**
     * <p>
     * Delete a record by ID
     * </p>
     *
     * @param id primary key
     */
    boolean deleteById(Serializable id);

    /**
     * <p>
     * Delete a batch of records by ID
     * </p>
     *
     * @param idList list of primary keys
     */
    boolean deleteBatchIds(Collection<? extends Serializable> idList);
}