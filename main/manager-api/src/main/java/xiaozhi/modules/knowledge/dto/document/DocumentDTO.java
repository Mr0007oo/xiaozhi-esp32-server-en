package xiaozhi.modules.knowledge.dto.document;

import lombok.*;
import io.swagger.v3.oas.annotations.media.Schema;
import java.io.Serializable;
import java.util.List;
import java.util.Map;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonAlias;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import jakarta.validation.constraints.*;

/**
 * Document management aggregate DTO
 */
@Schema(description = "Document management aggregate DTO")
@JsonIgnoreProperties(ignoreUnknown = true)
public class DocumentDTO {

    /**
     * Upload document request parameters
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Upload document request parameters")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class UploadReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Knowledge-base ID (ownership must be specified)", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("dataset_id")
        @NotBlank(message = "Knowledge-base ID must not be empty")
        private String datasetId;

        @Schema(description = "File name (if specified, overrides the original name)")
        private String name;

        @Schema(description = "Chunking method")
        @JsonProperty("chunk_method")
        private DocumentDTO.InfoVO.ChunkMethod chunkMethod;

        @Schema(description = "Parsing parameter configuration")
        @JsonProperty("parser_config")
        private DocumentDTO.InfoVO.ParserConfig parserConfig;

        @Schema(description = "Virtual folder path (default: /)")
        @JsonProperty("parent_path")
        private String parentPath;

        @Schema(description = "Metadata fields")
        @JsonProperty("meta")
        private Map<String, Object> metaFields;

        @Schema(description = "File binary stream (supports PDF, DOCX, TXT, MD, and more)", requiredMode = Schema.RequiredMode.REQUIRED)
        @NotNull(message = "Uploaded file must not be empty")
        private org.springframework.web.multipart.MultipartFile file;
    }

    /**
     * Update document request parameters
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Update document request parameters")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class UpdateReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "New document name (must include the file extension and cannot change the original type)")
        private String name;

        @Schema(description = "Enabled/disabled status (true: enabled, false: disabled; disabled items are excluded from retrieval)")
        private Boolean enabled;

        @Schema(description = "New parsing method (changing this resets the parsing status)")
        @JsonProperty("chunk_method")
        private InfoVO.ChunkMethod chunkMethod;

        @Schema(description = "New parser details (should be used with chunk_method)")
        @JsonProperty("parser_config")
        private InfoVO.ParserConfig parserConfig;
    }

    /**
     * List documents request parameters
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "List documents request parameters")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ListReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Page number (default: 1)")
        private Integer page;

        @Schema(description = "Items per page (default: 30)")
        @JsonProperty("page_size")
        private Integer pageSize;

        @Schema(description = "Sort field (options: create_time, name, size; default: create_time)")
        private String orderby;

        @Schema(description = "Whether to sort in descending order (true: latest/largest first; false: oldest/smallest first; default: true)")
        private Boolean desc;

        @Schema(description = "Exact filter: document ID")
        private String id;

        @Schema(description = "Exact filter: full document name (including extension)")
        private String name;

        @Schema(description = "Fuzzy search: document-name keyword")
        private String keywords;

        @Schema(description = "Filter: file-extension list (for example, ['pdf', 'docx'])")
        private List<String> suffix;

        @Schema(description = "Filter: run-status list")
        private List<InfoVO.RunStatus> run;

        @Schema(description = "Filter: start creation time (timestamp in milliseconds)")
        @JsonProperty("create_time_from")
        private Long createTimeFrom;

        @Schema(description = "Filter: end creation time (timestamp in milliseconds)")
        @JsonProperty("create_time_to")
        private Long createTimeTo;
    }

    /**
     * Batch document-operation request parameters (used for deletion, parsing, etc.)
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Batch document-operation request parameters")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class BatchIdReq implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Document ID list", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("ids") // For compatibility, document_ids could also be supported, but the unified field here is ids
        @JsonAlias("document_ids")
        @NotEmpty(message = "Document ID list must not be empty")
        private List<String> ids;
    }

    /**
     * Knowledge-base document information VO
     */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @Schema(description = "Knowledge-base document information")
    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class InfoVO implements Serializable {
        private static final long serialVersionUID = 1L;

        @Schema(description = "Document ID (Unique identifier)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String id;

        @Schema(description = "Document thumbnail URL (Base64 or link)")
        private String thumbnail;

        @Schema(description = "Owning knowledge-base ID", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("dataset_id")
        private String datasetId;

        @Schema(description = "Document parsing method (determines how the document is chunked)")
        @JsonProperty("chunk_method")
        private ChunkMethod chunkMethod;

        @Schema(description = "Associated ETL pipeline ID (if any)")
        @JsonProperty("pipeline_id")
        private String pipelineId;

        @Schema(description = "Document parser details")
        @JsonProperty("parser_config")
        private ParserConfig parserConfig;

        @Schema(description = "Source type (for example, local, s3, or url)")
        @JsonProperty("source_type")
        private String sourceType;

        @Schema(description = "Document file type (for example, pdf, docx, or txt)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String type;

        @Schema(description = "Creator user ID")
        @JsonProperty("created_by")
        private String createdBy;

        @Schema(description = "Document name (including the extension)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String name;

        @Schema(description = "File storage path or location identifier")
        private String location;

        @Schema(description = "File size (bytes)")
        private Long size;

        @Schema(description = "Total token count included (calculated after parsing)")
        @JsonProperty("token_count")
        private Long tokenCount;

        @Schema(description = "Total chunk count included")
        @JsonProperty("chunk_count")
        private Long chunkCount;

        @Schema(description = "Parsing progress (0.0 to 1.0; 1.0 means complete)")
        private Double progress;

        @Schema(description = "Current progress description or error message")
        @JsonProperty("progress_msg")
        private String progressMsg;

        @Schema(description = "Processing start timestamp (RAGFlow RFC1123 format)")
        @JsonProperty("process_begin_at")
        private String processBeginAt;

        @Schema(description = "Total processing duration (seconds)")
        @JsonProperty("process_duration")
        private Double processDuration;

        @Schema(description = "Custom metadata fields (key-value pairs)")
        @JsonProperty("meta_fields")
        private Map<String, Object> metaFields;

        @Schema(description = "File extension (without the dot)")
        private String suffix;

        @Schema(description = "Document parsing run status")
        private RunStatus run;

        @Schema(description = "Document availability (1: enabled/normal, 0: disabled/invalid)", requiredMode = Schema.RequiredMode.REQUIRED)
        private String status;

        @Schema(description = "Creation time (timestamp, milliseconds)", requiredMode = Schema.RequiredMode.REQUIRED)
        @JsonProperty("create_time")
        private Long createTime;

        @Schema(description = "Creation date (RAGFlow RFC1123 format)")
        @JsonProperty("create_date")
        private String createDate;

        @Schema(description = "Last update time (timestamp, milliseconds)")
        @JsonProperty("update_time")
        private Long updateTime;

        @Schema(description = "Last update date (RAGFlow RFC1123 format)")
        @JsonProperty("update_date")
        private String updateDate;

        /**
         * Parsing-method enum (ChunkMethod)
         */
        public enum ChunkMethod {
            @Schema(description = "General mode: suitable for most plain-text or mixed documents")
            @JsonProperty("naive")
            NAIVE,
            @Schema(description = "Manual mode: allows users to edit chunks manually")
            @JsonProperty("manual")
            MANUAL,
            @Schema(description = "Q&A mode: optimized for documents in Q&A format")
            @JsonProperty("qa")
            QA,
            @Schema(description = "Table mode: optimized for Excel or CSV table data")
            @JsonProperty("table")
            TABLE,
            @Schema(description = "Academic-paper mode: optimized for academic paper layouts")
            @JsonProperty("paper")
            PAPER,
            @Schema(description = "Book mode: optimized for book-chapter structure")
            @JsonProperty("book")
            BOOK,
            @Schema(description = "Legal-document mode: optimized for legal provisions")
            @JsonProperty("laws")
            LAWS,
            @Schema(description = "Presentation mode: optimized for PPT and similar presentation files")
            @JsonProperty("presentation")
            PRESENTATION,
            @Schema(description = "Image mode: performs OCR and description for image content")
            @JsonProperty("picture")
            PICTURE,
            @Schema(description = "Whole-document mode: treat the whole document as one chunk")
            @JsonProperty("one")
            ONE,
            @Schema(description = "Knowledge-graph mode: extracts entities and relationships to build a graph")
            @JsonProperty("knowledge_graph")
            KNOWLEDGE_GRAPH,
            @Schema(description = "Email mode: optimized for email formatting")
            @JsonProperty("email")
            EMAIL;
        }

        /**
         * Run-status enum (RunStatus)
         */
        public enum RunStatus {
            @Schema(description = "Not started: waiting in the parsing queue")
            @JsonProperty("UNSTART")
            UNSTART,
            @Schema(description = "In progress: parsing or indexing")
            @JsonProperty("RUNNING")
            RUNNING,
            @Schema(description = "Canceled: canceled manually by the user")
            @JsonProperty("CANCEL")
            CANCEL,
            @Schema(description = "Completed: parsing succeeded")
            @JsonProperty("DONE")
            DONE,
            @Schema(description = "Failed: an error occurred during parsing")
            @JsonProperty("FAIL")
            FAIL;
        }

        /**
         * Layout-recognition-model enum
         */
        public enum LayoutRecognize {
            @Schema(description = "Deep-document-understanding model: suitable for complex layouts")
            @JsonProperty("DeepDOC")
            DeepDOC,
            @Schema(description = "Simple-rule model: suitable for plain text")
            @JsonProperty("Simple")
            Simple;
        }

        @Data
        @Builder
        @NoArgsConstructor
        @AllArgsConstructor
        @Schema(description = "Document parser parameter configuration")
        @JsonIgnoreProperties(ignoreUnknown = true)
        public static class ParserConfig implements Serializable {
            private static final long serialVersionUID = 1L;

            @Schema(description = "Maximum chunk token count (recommended: 512, 1024, or 2048)")
            @JsonProperty("chunk_token_num")
            private Integer chunkTokenNum;

            @Schema(description = "Segment separator (supports escape characters, for example, \\n)")
            private String delimiter;

            @Schema(description = "Layout recognition model (DeepDOC/Simple)")
            @JsonProperty("layout_recognize")
            private LayoutRecognize layoutRecognize;

            @Schema(description = "Whether to convert Excel to an HTML table")
            @JsonProperty("html4excel")
            private Boolean html4excel;

            @Schema(description = "Automatically extracted keyword count (0 disables extraction)")
            @JsonProperty("auto_keywords")
            private Integer autoKeywords;

            @Schema(description = "Automatically generated question count (0 disables generation)")
            @JsonProperty("auto_questions")
            private Integer autoQuestions;

            @Schema(description = "Automatically generated tag count")
            @JsonProperty("topn_tags")
            private Integer topnTags;

            @Schema(description = "RAPTOR advanced indexing configuration")
            private RaptorConfig raptor;

            @Schema(description = "GraphRAG knowledge-graph configuration")
            @JsonProperty("graphrag")
            private GraphRagConfig graphRag;

            @Data
            @Builder
            @NoArgsConstructor
            @AllArgsConstructor
            @Schema(description = "RAPTOR (recursive-abstraction-index) configuration")
            @JsonIgnoreProperties(ignoreUnknown = true)
            public static class RaptorConfig implements Serializable {
                private static final long serialVersionUID = 1L;
                @Schema(description = "Whether to enable RAPTOR indexing")
                @JsonProperty("use_raptor")
                private Boolean useRaptor;
            }

            @Data
            @Builder
            @NoArgsConstructor
            @AllArgsConstructor
            @Schema(description = "GraphRAG (graph-enhanced retrieval) configuration")
            @JsonIgnoreProperties(ignoreUnknown = true)
            public static class GraphRagConfig implements Serializable {
                private static final long serialVersionUID = 1L;
                @Schema(description = "Whether to enable GraphRAG indexing")
                @JsonProperty("use_graphrag")
                private Boolean useGraphRag;
            }
        }
    }
}
