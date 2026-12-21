-- Add the PowerMem memory model provider
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`)
VALUES ('SYSTEM_Memory_powermem', 'Memory', 'powermem', 'PowerMem Memory', '[
  {"key":"enable_user_profile","label":"Enable user profile","type":"boolean"},
  {"key":"llm_provider","label":"LLM provider","type":"string"},
  {"key":"llm_api_key","label":"LLM API key","type":"string"},
  {"key":"llm_model","label":"LLM model","type":"string"},
  {"key":"openai_base_url","label":"OpenAI base URL","type":"string"},
  {"key":"embedding_provider","label":"Embedding provider","type":"string"},
  {"key":"embedding_api_key","label":"Embedding API key","type":"string"},
  {"key":"embedding_model","label":"Embedding model","type":"string"},
  {"key":"embedding_openai_base_url","label":"Embedding OpenAI base URL","type":"string"},
  {"key":"embedding_dims","label":"Embedding dimensions","type":"integer"},
  {"key":"vector_store","label":"Vector store configuration (JSON)","type":"dict"}
]', 4, 1, NOW(), 1, NOW());

-- Add the PowerMem memory model configuration
INSERT INTO `ai_model_config` VALUES (
  'Memory_powermem',
  'Memory',
  'powermem',
  'PowerMem Memory',
  0,
  1,
  '{\"type\": \"powermem\", \"enable_user_profile\": true, \"llm_provider\": \"openai\", \"llm_api_key\": \"your LLM API key\", \"llm_model\": \"qwen-plus\", \"openai_base_url\": \"\", \"embedding_provider\": \"openai\", \"embedding_api_key\": \"your embedding model API key\", \"embedding_model\": \"text-embedding-v4\", \"embedding_openai_base_url\": \"https://api.openai.com/v1\", \"embedding_dims\": \"\", \"vector_store\": {\"provider\": \"sqlite\", \"config\": {}}}',
  NULL,
  NULL,
  4,
  NULL,
  NULL,
  NULL,
  NULL
);


-- PowerMem memory configuration documentation
UPDATE `ai_model_config` SET
`doc_link` = 'https://github.com/oceanbase/powermem',
`remark` = 'PowerMem is an open-source agent memory component from OceanBase that uses a local LLM to summarize memories.
GitHub: https://github.com/oceanbase/powermem
Website: https://www.powermem.ai/
Usage examples: https://github.com/oceanbase/powermem/tree/main/examples

[Cost information]
PowerMem itself is free; actual costs depend on the selected LLM and database:
- Using sqlite + a free LLM (such as glm-4-flash) = completely free
- Using a cloud LLM or cloud database = charged according to the corresponding service

[enable_user_profile] User profile feature
- false: Use standard memory mode (AsyncMemory)
- true: Use user profile mode (UserMemory), automatically extracting user information
- User profiles are supported by: oceanbase, seekdb, sqlite (powermem 0.3.0+)

[llm] LLM configuration - used for memory summarization and user profile extraction
  provider: LLM provider; supported values:
    - qwen: Tongyi Qianwen (https://bailian.console.aliyun.com/?apiKey=1#/api-key)
    - openai: OpenAI-compatible API
    - zhipu: Zhipu AI (https://bigmodel.cn/usercenter/proj-mgmt/apikeys) - the free glm-4-flash is recommended
  config: LLM configuration parameters
    - api_key: API key (required)
    - model: Model name, such as qwen-plus or glm-4-flash
    - openai_base_url: Custom service URL (optional), such as https://api.openai.com/v1
  Examples:
    {"provider": "zhipu", "config": {"api_key": "your_key", "model": "glm-4-flash"}}
    {"provider": "qwen", "config": {"api_key": "your_key", "model": "qwen-plus"}}

[embedder] Embedding configuration - used to vectorize memory content
  provider: Embedding model provider; supported values:
    - qwen: Tongyi Qianwen
    - openai: OpenAI-compatible API
  config: Embedding configuration parameters
    - api_key: API key (required)
    - model: Model name, such as text-embedding-v4 or text-embedding-3-small
    - openai_base_url: Custom service URL (optional)
    - embedding_dims: Vector dimensions (optional); configure when not 1536
  Example:
    {"provider": "openai", "config": {"api_key": "your_key", "model": "text-embedding-v4", "openai_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1"}}

[vector_store] Database storage configuration - used to store vectorized memories
  provider: Database type; supported values:
    - sqlite: Lightweight local database (recommended for getting started; no extra configuration required)
    - oceanbase: OceanBase database (recommended for production and best performance)
    - seekdb: SeekDB (recommended, integrated storage for AI applications)
    - postgres: PostgreSQL database

  SQLite configuration (no extra configuration required):
    {"provider": "sqlite", "config": {}}

  OceanBase configuration example:
    {"provider": "oceanbase", "config": {
      "host": "127.0.0.1",
      "port": 2881,
      "user": "root@test",
      "password": "your_password",
      "db_name": "powermem",
      "collection_name": "memories",
      "embedding_model_dims": 1024
    }}
  Note:
    - collection_name: Default table name; if a dimension error occurs during creation, delete this table or change its name.
    - embedding_model_dims: Embedding vector dimensions; must match the dimensions of the embedder model.
      For example, Zhipu embedding-2 has 1024 dimensions and embedding-3 has 2048 dimensions.

[Recommended configuration combinations]
1. Completely free option:
   - LLM: zhipu + glm-4-flash (free)
   - Embedder: Tongyi Qianwen text-embedding-v4
   - Database: sqlite

2. Production option:
   - LLM: qwen-plus or another commercial model
   - Embedder: text-embedding-v4
   - Database: oceanbase or seekdb
'
WHERE `id` = 'Memory_powermem';
