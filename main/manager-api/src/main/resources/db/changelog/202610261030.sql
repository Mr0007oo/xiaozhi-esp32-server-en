-- Add a setting to include speaker identity with MCP endpoint calls
delete from `sys_params` where param_code = 'mcp_forward_speaker';
INSERT INTO `sys_params` (id, param_code, param_value, value_type, param_type, remark)
VALUES (313, 'mcp_forward_speaker', 'true', 'boolean', 1, 'Whether to include speaker identity with MCP calls');
