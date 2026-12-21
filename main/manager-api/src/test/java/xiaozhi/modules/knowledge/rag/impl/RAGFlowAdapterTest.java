package xiaozhi.modules.knowledge.rag.impl;

import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.Map;

import org.junit.jupiter.api.Test;

import xiaozhi.common.exception.RenException;

class RAGFlowAdapterTest {

    @Test
    void rejectsEnglishSeedApiKeyPlaceholder() {
        RAGFlowAdapter adapter = new RAGFlowAdapter();

        assertThrows(RenException.class,
                () -> adapter.validateConfig(Map.of("base_url", "http://localhost", "api_key", "your RAG key")));
    }

    @Test
    void continuesToRejectChineseSeedApiKeyPlaceholder() {
        RAGFlowAdapter adapter = new RAGFlowAdapter();

        assertThrows(RenException.class,
                () -> adapter.validateConfig(Map.of("base_url", "http://localhost", "api_key", "你的RAG密钥")));
    }
}
