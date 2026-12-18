package xiaozhi.modules.agent.dao;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.ResultMap;

import org.apache.ibatis.annotations.Select;
import xiaozhi.common.dao.BaseDao;
import xiaozhi.modules.agent.entity.AgentEntity;
import xiaozhi.modules.agent.vo.AgentInfoVO;

@Mapper
public interface AgentDao extends BaseDao<AgentEntity> {
    /**
     * Get the number of devices assigned to an agent
     * 
     * @param agentId agent ID
     * @return number of devices
     */
    Integer getDeviceCountByAgentId(@Param("agentId") String agentId);

    /**
     * Get the default agent for a device by its MAC address
     *
     * @param macAddress device MAC address
     * @return default agent information
     */
    @Select(" SELECT a.* FROM ai_device d " +
            " LEFT JOIN ai_agent a ON d.agent_id = a.id " +
            " WHERE d.mac_address = #{macAddress} " +
            " ORDER BY d.id DESC LIMIT 1")
    @ResultMap("xiaozhi.modules.agent.dao.AgentDao.AgentEntityMap")
    AgentEntity getDefaultAgentByMacAddress(@Param("macAddress") String macAddress);

    /**
     * Get agent information, including plugin information, by ID
     *
     * @param agentId agent ID
     */
    AgentInfoVO selectAgentInfoById(@Param("agentId") String agentId);

    /**
     * Lock the agent record to serialize configuration writes for the same agent
     *
     * @param agentId agent ID
     */
    AgentEntity selectByIdForUpdate(@Param("agentId") String agentId);

    /**
     * Write exactly the agent fields covered by the snapshot, including null values in the target snapshot.
     * Do not update fields outside the snapshot, such as the owner or creation metadata.
     *
     * @param agent agent with the target snapshot applied
     * @return number of affected rows
     */
    int updateSnapshotFields(@Param("agent") AgentEntity agent);
}
