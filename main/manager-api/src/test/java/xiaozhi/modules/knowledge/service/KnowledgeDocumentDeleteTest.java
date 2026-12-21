package xiaozhi.modules.knowledge.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.mockStatic;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.MockedStatic;
import org.mockito.junit.jupiter.MockitoExtension;

import xiaozhi.modules.knowledge.dao.DocumentDao;
import xiaozhi.modules.knowledge.dto.document.DocumentDTO;
import xiaozhi.modules.knowledge.entity.DocumentEntity;
import xiaozhi.modules.knowledge.rag.KnowledgeBaseAdapter;
import xiaozhi.modules.knowledge.rag.KnowledgeBaseAdapterFactory;
import xiaozhi.modules.knowledge.service.impl.KnowledgeFilesServiceImpl;

/**
 * Batch document deletion: duplicate IDs are not misclassified as unauthorized, and full-library deletion is not limited by the retrieval page size.
 */
@ExtendWith(MockitoExtension.class)
class KnowledgeDocumentDeleteTest {
    private static final String DATASET_ID = "rag-uuid";
    private static final Map<String, Object> CONFIG = Map.of("type", "ragflow", "base_url", "http://ragflow.local",
            "api_key", "key");

    @Mock private KnowledgeBaseService datasets;
    @Mock private DocumentDao documentDao;
    private KnowledgeFilesServiceImpl service;

    @BeforeEach
    void setUp() throws Exception {
        service = new KnowledgeFilesServiceImpl(datasets, documentDao, null, null);
        // In tests, self is an @Lazy proxy that points back to the test subject itself
        Field self = KnowledgeFilesServiceImpl.class.getDeclaredField("self");
        self.setAccessible(true);
        self.set(service, service);
    }

    /**
     * Deduplicate repeated IDs before comparing row counts to avoid misclassifying them as unauthorized.
     */
    @Test
    void dedupesIdsInsteadOfRejectingRepeats() {
        when(documentDao.selectList(any())).thenReturn(List.of(document("doc-1", DATASET_ID)));
        when(datasets.getRAGConfigByDatasetId(DATASET_ID)).thenReturn(CONFIG);
        withAdapter(adapter -> {
            DocumentDTO.BatchIdReq req = DocumentDTO.BatchIdReq.builder()
                    .ids(new ArrayList<>(List.of("doc-1", "doc-1"))).build();

            service.deleteDocuments(DATASET_ID, req);

            assertEquals(List.of("doc-1"), req.getIds());
            verify(adapter).deleteDocument(DATASET_ID, req);
        });
    }

    /**
     * Full-library deletion removes all documents at once and must succeed even beyond the retrieval API's 100-item limit.
     */
    @Test
    void allowsDeletingDatasetWithMoreThanBatchLimitDocuments() {
        List<String> ids = new ArrayList<>();
        for (int i = 1; i <= 150; i++) {
            ids.add("doc-" + i);
        }
        when(documentDao.selectList(any())).thenReturn(ids.stream().map(id -> document(id, DATASET_ID)).toList());
        when(datasets.getRAGConfigByDatasetId(DATASET_ID)).thenReturn(CONFIG);
        withAdapter(adapter -> {
            DocumentDTO.BatchIdReq req = DocumentDTO.BatchIdReq.builder().ids(new ArrayList<>(ids)).build();

            service.deleteDocuments(DATASET_ID, req);

            assertEquals(ids, req.getIds());
            verify(adapter).deleteDocument(DATASET_ID, req);
        });
    }

    /**
     * Close static mocks with try-with-resources to avoid leaking state into the next case.
     */
    private void withAdapter(Consumer<KnowledgeBaseAdapter> action) {
        KnowledgeBaseAdapter adapter = mock(KnowledgeBaseAdapter.class);
        try (MockedStatic<KnowledgeBaseAdapterFactory> factory = mockStatic(KnowledgeBaseAdapterFactory.class)) {
            factory.when(() -> KnowledgeBaseAdapterFactory.isAdapterTypeRegistered("ragflow")).thenReturn(true);
            factory.when(() -> KnowledgeBaseAdapterFactory.getAdapter("ragflow", CONFIG)).thenReturn(adapter);
            action.accept(adapter);
        }
    }

    private static DocumentEntity document(String documentId, String datasetId) {
        DocumentEntity document = new DocumentEntity();
        document.setDocumentId(documentId);
        document.setDatasetId(datasetId);
        return document;
    }
}
