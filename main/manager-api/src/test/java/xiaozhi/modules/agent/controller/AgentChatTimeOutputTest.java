package xiaozhi.modules.agent.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import xiaozhi.modules.agent.dto.AgentChatSessionDTO;
import xiaozhi.modules.security.config.WebMvcConfig;

@DisplayName("Chat-time output shape in JSON")
class AgentChatTimeOutputTest {

    /** Actual instant 2026-07-10T13:21:42Z, which is 21:21:42 Beijing time */
    private static final Instant INSTANT = Instant.parse("2026-07-10T13:21:42Z");
    private static final long EPOCH_MILLIS = INSTANT.toEpochMilli();
    private static final ZoneId DISPLAY_ZONE = ZoneId.of("Asia/Shanghai");

    @Test
    @DisplayName("Session DTO: timestamp serialized as a string and compatibility field retains the legacy wall-clock text")
    void sessionPayloadKeepsBothFields() {
        AgentChatSessionDTO session = new AgentChatSessionDTO();
        session.setCreatedAtTimestamp(EPOCH_MILLIS);
        session.setCreatedAt(LocalDateTime.ofInstant(INSTANT, DISPLAY_ZONE));

        JsonNode payload = objectMapper().valueToTree(session);

        assertTrue(payload.path("createdAtTimestamp").isTextual(), "Long timestamps must be serialized as strings");
        assertEquals(EPOCH_MILLIS, Long.parseLong(payload.path("createdAtTimestamp").asText()));
        assertEquals("2026-07-10 21:21:42", payload.path("createdAt").asText(),
                "The compatibility field must preserve the legacy contract, or legacy-client timestamps will change");
    }

    @Test
    @DisplayName("Session DTO: both fields are empty when time is missing; it must not become 1970")
    void sessionPayloadKeepsNulls() {
        JsonNode payload = objectMapper().valueToTree(new AgentChatSessionDTO());

        assertTrue(payload.path("createdAtTimestamp").isNull());
        assertTrue(payload.path("createdAt").isNull());
    }

    private ObjectMapper objectMapper() {
        return new WebMvcConfig().jackson2HttpMessageConverter().getObjectMapper();
    }
}
