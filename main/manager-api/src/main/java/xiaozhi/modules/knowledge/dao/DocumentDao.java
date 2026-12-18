package xiaozhi.modules.knowledge.dao;

import org.apache.ibatis.annotations.Mapper;
import xiaozhi.common.dao.BaseDao;
import xiaozhi.modules.knowledge.entity.DocumentEntity;

/**
 * Document data access object.
 */
@Mapper
public interface DocumentDao extends BaseDao<DocumentEntity> {
}
