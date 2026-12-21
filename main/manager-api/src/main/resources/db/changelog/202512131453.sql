-- Remove the server module token authentication toggle parameter
delete from `sys_params` where param_code = 'server.auth.enabled';

-- Add the server module token authentication toggle parameter
INSERT INTO `sys_params` (id, param_code, param_value, value_type, param_type, remark) VALUES 
(122, 'server.auth.enabled', 'true', 'boolean', 1, 'Whether token authentication is enabled for the server module');