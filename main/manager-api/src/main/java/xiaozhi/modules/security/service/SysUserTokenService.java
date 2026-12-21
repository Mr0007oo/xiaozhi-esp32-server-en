package xiaozhi.modules.security.service;

import xiaozhi.common.page.TokenDTO;
import xiaozhi.common.service.BaseService;
import xiaozhi.common.utils.Result;
import xiaozhi.modules.security.entity.SysUserTokenEntity;
import xiaozhi.modules.sys.dto.PasswordDTO;
import xiaozhi.modules.sys.dto.SysUserDTO;

/**
 * User token
 * Copyright (c) Renren Open Source. All rights reserved.
 * Website: https://www.renren.io
 */
public interface SysUserTokenService extends BaseService<SysUserTokenEntity> {

    /**
     * Generate a token
     *
     * @param userId user ID
     */
    Result<TokenDTO> createToken(Long userId);

    /**
     * Exchange an old token for a new one; the old token expires immediately
     *
     * @param oldToken old token string
     */
    Result<TokenDTO> refreshToken(String oldToken);

    SysUserDTO getUserByToken(String token);

    /**
     * Log out
     *
     * @param userId user ID
     */
    void logout(Long userId);

    /**
     * Change the password
     *
     * @param userId
     * @param passwordDTO
     */
    void changePassword(Long userId, PasswordDTO passwordDTO);

}