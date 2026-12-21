package xiaozhi.modules.agent.service.impl;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

import org.apache.ibatis.executor.Executor;
import org.apache.ibatis.mapping.BoundSql;
import org.apache.ibatis.mapping.MappedStatement;
import org.apache.ibatis.session.ResultHandler;
import org.apache.ibatis.session.RowBounds;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import com.baomidou.mybatisplus.extension.plugins.MybatisPlusInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.InnerInterceptor;

import xiaozhi.common.constant.Constant;
import xiaozhi.common.page.PageData;
import xiaozhi.modules.agent.dto.AgentChatHistoryDTO;
import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.agent.service.AgentChatHistoryService;
import xiaozhi.testsupport.IntegrationTestEnvironment;

/**
 * End-to-end chat timestamp regression: connect to real MySQL with the connection timezone fixed to Asia/Shanghai.
 * Attaching a timezone manually with {@code LocalDateTime.atZone(ZoneOffset.UTC)} when reading shifts assertions by 8 hours.
 */
@SpringBootTest
@ActiveProfiles("dev")
@Transactional
@DisplayName("Cross-time-zone end-to-end chat-timestamp regression")
class AgentChatTimestampIntegrationTest {

    /** Fixed instant 2026-07-10T13:21:42.123Z, which is 21:21:42.123 Beijing time */
    private static final long WRITTEN_INSTANT = 1783689702123L;

    /** The wall-clock value that the same instant should show in a +08 connection time zone */
    private static final LocalDateTime WALL_CLOCK_IN_SHANGHAI = LocalDateTime.of(2026, 7, 10, 21, 21, 42, 123_000_000);

    @BeforeAll
    static void checkDependencies() {
        IntegrationTestEnvironment.requireDatabaseAndRedis();
    }

    /**
     * Do not change the configuration file; only switch this test data source to the +08 connection time zone.
     * This reproduces production (+08) read semantics even when local development configuration says UTC.
     */
    @DynamicPropertySource
    static void connectWithNonUtcTimezone(DynamicPropertyRegistry registry) {
        String url = IntegrationTestEnvironment.resolveDatasourceUrl();
        if (url == null || url.isBlank()) {
            return;
        }
        String shanghai = withServerTimezone(url, "Asia/Shanghai");
        registry.add("spring.datasource.druid.url", () -> shanghai);
        registry.add("spring.datasource.url", () -> shanghai);
    }

    @Autowired
    private AgentChatHistoryService agentChatHistoryService;

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private MybatisPlusInterceptor mybatis;

    @Test
    @DisplayName("The session timestamp equals the write time rather than a timezone-shifted value")
    void sessionTimestampPointsToWrittenInstant() {
        String agentId = uniqueId("agent");
        String sessionId = uniqueId("session");
        insertMessage(agentId, sessionId, WRITTEN_INSTANT);

        PageData<AgentChatSessionDTO> page = agentChatHistoryService.getSessionListByAgentId(
                Map.of("agentId", agentId, Constant.PAGE, 1, Constant.LIMIT, 10));

        assertEquals(1, page.getList().size(), "There should be exactly one session");
        AgentChatSessionDTO session = page.getList().get(0);
        assertEquals(WRITTEN_INSTANT, session.getCreatedAtTimestamp(),
                "The session timestamp must be the absolute write-time instant; an 8-hour shift indicates LocalDateTime is applying a zone itself");
        assertEquals(WALL_CLOCK_IN_SHANGHAI, session.getCreatedAt(),
                "The compatibility field must preserve legacy semantics: wall-clock time read under a +08 connection time zone");
    }

    @Test
    @DisplayName("Sessions with the same latest-message time are sorted by session ID so pagination does not duplicate or omit records")
    void tiedSessionTimestampsHaveStablePageOrder() {
        String agentId = uniqueId("agent");
        for (String sessionId : List.of("b", "a", "c")) {
            insertMessage(agentId, agentId + sessionId, WRITTEN_INSTANT);
        }
        insertMessage(agentId, agentId + "d", WRITTEN_INSTANT - 1);

        for (int page = 1; page <= 2; page++) {
            PageData<AgentChatSessionDTO> result = agentChatHistoryService.getSessionListByAgentId(
                    Map.of("agentId", agentId, Constant.PAGE, page, Constant.LIMIT, 2));
            assertEquals(4, result.getTotal());
            assertEquals(page == 1 ? List.of(agentId + "c", agentId + "b") : List.of(agentId + "a", agentId + "d"),
                    result.getList().stream().map(AgentChatSessionDTO::getSessionId).toList());
        }
    }

    @Test
    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    @DisplayName("After counting, adding a session must not displace a record that belonged on the original last page")
    void countAndRowsSeeTheSameSessions() {
        String agentId = uniqueId("agent");
        List<InnerInterceptor> original = new ArrayList<>(mybatis.getInterceptors());
        try {
            insertMessage(agentId, agentId + "a", WRITTEN_INSTANT);
            insertMessage(agentId, agentId + "b", WRITTEN_INSTANT + 1);
            // After the pagination plugin has counted rows, add a session on a second database connection before the list query.
            mybatis.addInnerInterceptor(new InnerInterceptor() {
                @Override
                public void beforeQuery(Executor executor, MappedStatement statement, Object parameter,
                        RowBounds bounds, ResultHandler handler, BoundSql sql) {
                    if (statement.getId().endsWith(".selectSessionPage")
                            && parameter instanceof Map<?, ?> params && agentId.equals(params.get("agentId"))) {
                        CompletableFuture.runAsync(() -> insertMessage(agentId, agentId + "c", WRITTEN_INSTANT + 2))
                                .join();
                    }
                }
            });
            PageData<AgentChatSessionDTO> result = agentChatHistoryService.getSessionListByAgentId(
                    Map.of("agentId", agentId, Constant.PAGE, 1, Constant.LIMIT, 2));
            assertEquals(3, jdbc.queryForObject(
                    "SELECT COUNT(*) FROM ai_agent_chat_history WHERE agent_id = ?", Integer.class, agentId));
            assertEquals(2, result.getTotal());
            assertEquals(List.of(agentId + "b", agentId + "a"),
                    result.getList().stream().map(AgentChatSessionDTO::getSessionId).toList());
        } finally {
            mybatis.setInterceptors(original);
            jdbc.update("DELETE FROM ai_agent_chat_history WHERE agent_id = ?", agentId);
        }
    }

    @Test
    @DisplayName("The message timestamp equals the write time and shares the same source as the session time")
    void messageTimestampPointsToWrittenInstant() {
        String agentId = uniqueId("agent");
        String sessionId = uniqueId("session");
        insertMessage(agentId, sessionId, WRITTEN_INSTANT);

        List<AgentChatHistoryDTO> messages = agentChatHistoryService.getChatHistoryBySessionId(agentId, sessionId);

        assertEquals(1, messages.size(), "Exactly one message should be returned");
        assertEquals(WRITTEN_INSTANT, messages.get(0).getCreatedAtTimestamp());
        assertEquals(WRITTEN_INSTANT, messages.get(0).getCreatedAt().getTime(),
                "The compatibility field must preserve legacy semantics and match the absolute database timestamp");
    }

    /** Writing with setTimestamp simulates application-side writing under the connection time zone */
    private void insertMessage(String agentId, String sessionId, long instant) {
        Timestamp timestamp = new Timestamp(instant);
        jdbc.update("INSERT INTO ai_agent_chat_history"
                + " (mac_address, agent_id, session_id, chat_type, content, created_at, updated_at)"
                + " VALUES (?, ?, ?, ?, ?, ?, ?)",
                "aa:bb:cc:dd:ee:ff", agentId, sessionId, 1, "时区回归测试", timestamp, timestamp);
    }

    private static String uniqueId(String prefix) {
        return prefix + "-" + UUID.randomUUID().toString().replace("-", "").substring(0, 12);
    }

    /** Replace serverTimezone in the connection string with the specified value, or append it if absent */
    static String withServerTimezone(String url, String zone) {
        if (url.contains("serverTimezone=")) {
            return url.replaceAll("serverTimezone=[^&]*", "serverTimezone=" + zone);
        }
        String separator = url.contains("?") ? "&" : "?";
        return url + separator + "serverTimezone=" + zone;
    }
}
