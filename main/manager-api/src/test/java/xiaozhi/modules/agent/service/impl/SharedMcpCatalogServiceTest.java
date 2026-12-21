package xiaozhi.modules.agent.service.impl;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;
import xiaozhi.common.constant.Constant;
import xiaozhi.common.exception.ErrorCode;
import xiaozhi.common.utils.MessageUtils;
import xiaozhi.common.exception.RenException;
import xiaozhi.modules.agent.controller.AgentMcpAccessPointController;
import xiaozhi.modules.agent.service.AgentService;
import xiaozhi.modules.sys.service.SysParamsService;

class SharedMcpCatalogServiceTest {
    @Test
    void proxiesOnlyNamesWithAScopedCredentialAndAnEncodedServiceKey() throws Exception {
        var http = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        var header = new AtomicReference<String>();
        var query = new AtomicReference<String>();
        var body = new AtomicReference<>("[\"Health.Check\"]");
        http.createContext("/internal/shared-mcp/catalog", exchange -> {
            header.set(exchange.getRequestHeaders().getFirst("Authorization"));
            query.set(exchange.getRequestURI().getRawQuery());
            byte[] bytes = body.get().getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(200, bytes.length);
            try (var out = exchange.getResponseBody()) { out.write(bytes); }
        });
        http.start();
        try {
            var params = mock(SysParamsService.class);
            when(params.getValue(Constant.SERVER_SECRET, true)).thenReturn("fixture");
            var catalog = new SharedMcpCatalogService("http://127.0.0.1:" + http.getAddress().getPort(), params);
            assertEquals(List.of("Health.Check"), catalog.list("H&Y"));
            assertEquals("server=H%26Y", query.get());
            assertEquals("Bearer 6c9f5a1c265213c2d9cd56c239311a572de71b55708d1bea48139e76296331da", header.get());
            body.set("{\"headers\":{}}");
            assertThrows(RenException.class, () -> catalog.list(null));
        } finally { http.stop(0); }
    }

    @Test
    void unauthorizedRoleCannotProbeAConfiguredService() {
        var catalog = mock(SharedMcpCatalogService.class);
        var agentService = mock(AgentService.class);
        when(agentService.checkAgentPermission("not-my-agent", null)).thenReturn(false);
        var controller = new AgentMcpAccessPointController(null, agentService, catalog);

        try (MockedStatic<MessageUtils> messages = mockStatic(MessageUtils.class)) {
            messages.when(() -> MessageUtils.getMessage(ErrorCode.MCP_ACCESS_POINT_TOOLS_LIST_NO_PERMISSION))
                    .thenReturn("You do not have permission to view this agent's MCP tool list");
            var result = controller.getSharedMcpCatalog("not-my-agent", "huiyu");
            assertNotEquals(0, result.getCode());
            assertEquals("You do not have permission to view this agent's MCP tool list", result.getMsg());
        }
        verify(agentService).checkAgentPermission("not-my-agent", null);
        verifyNoInteractions(catalog);
    }
}
