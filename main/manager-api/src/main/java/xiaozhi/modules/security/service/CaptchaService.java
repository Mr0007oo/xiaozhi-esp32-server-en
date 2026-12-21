package xiaozhi.modules.security.service;

import java.io.IOException;

import jakarta.servlet.http.HttpServletResponse;

/**
 * CAPTCHA and verification code
 * Copyright (c) Renren Open Source. All rights reserved.
 * Website: https://www.renren.io
 */
public interface CaptchaService {

    /**
     * Image CAPTCHA
     */
    void create(HttpServletResponse response, String uuid) throws IOException;

    /**
     * Validate the verification code
     * 
     * @param uuid   uuid
     * @param code   verification code
     * @param delete whether to delete the code
     * @return true: success, false: failure
     */
    boolean validate(String uuid, String code, Boolean delete);

    /**
     * Send an SMS verification code
     * 
     * @param phone mobile number
     */
    void sendSMSValidateCode(String phone);

    /**
     * Validate an SMS verification code
     * 
     * @param phone  mobile number
     * @param code   verification code
     * @param delete whether to delete the code
     * @return true: success, false: failure
     */
    boolean validateSMSValidateCode(String phone, String code, Boolean delete);
}
