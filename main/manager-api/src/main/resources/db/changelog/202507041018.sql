DROP TABLE IF EXISTS ai_agent_voice_print;
create table ai_agent_voice_print (
  id varchar(32) NOT NULL COMMENT 'Voiceprint ID',
  agent_id varchar(32)  NOT NULL COMMENT 'Associated agent ID',
  source_name varchar(50)  NOT NULL COMMENT 'Name of the person represented by the voiceprint',
  introduce varchar(200) COMMENT 'Description of the person represented by the voiceprint',
  create_date DATETIME COMMENT 'Creation time',
  creator bigint COMMENT 'Created by',
  update_date DATETIME COMMENT 'Modification time',
  updater bigint COMMENT 'Modified by',
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Agent voiceprint table'