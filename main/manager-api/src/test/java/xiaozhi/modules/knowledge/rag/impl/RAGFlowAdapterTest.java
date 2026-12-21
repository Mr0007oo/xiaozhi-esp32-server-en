package xiaozhi.modules.knowledge.rag.impl;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mockStatic;

import java.util.Map;

import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;

import xiaozhi.common.exception.ErrorCode;
import xiaozhi.common.utils.MessageUtils;

import xiaozhi.common.exception.RenException;

class RAGFlowAdapterTest {

    @Test
    void rejectsEnglishSeedApiKeyPlaceholder() {
        RAGFlowAdapter adapter = new RAGFlowAdapter();

        try (MockedStatic<MessageUtils> messages = mockStatic(MessageUtils.class)) {
            messages.when(() -> MessageUtils.getMessage(ErrorCode.RAG_API_ERROR_API_KEY_INVALID))
                    .thenReturn("Invalid RAG API key");
            assertThrows(RenException.class,
                    () -> adapter.validateConfig(Map.of("base_url", "http://localhost", "api_key", "your RAG key")));
        }
    }

    @Test
    void continuesToRejectChineseSeedApiKeyPlaceholder() {
        RAGFlowAdapter adapter = new RAGFlowAdapter();

        try (MockedStatic<MessageUtils> messages = mockStatic(MessageUtils.class)) {
            messages.when(() -> MessageUtils.getMessage(ErrorCode.RAG_API_ERROR_API_KEY_INVALID))
                    .thenReturn("Invalid RAG API key");
            assertThrows(RenException.class,
                    () -> adapter.validateConfig(Map.of("base_url", "http://localhost", "api_key", "你的RAG密钥")));
        }
    }
}
