package xiaozhi.modules.device.vo;

import java.util.Date;

import com.fasterxml.jackson.annotation.JsonFormat;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

@Data
@Schema(description = "VO for displaying the user's device list")
public class UserShowDeviceListVO {

    @Schema(description = "App version")
    private String appVersion;

    @Schema(description = "Bound user's name")
    private String bindUserName;

    @Schema(description = "Device model")
    private String deviceType;

    @Schema(description = "Device model (board)")
    private String board;

    @Schema(description = "Unique device identifier")
    private String id;

    @Schema(description = "MAC address")
    private String macAddress;

    @Schema(description = "Device alias")
    private String alias;

    @Schema(description = "Automatic update switch (0 disabled/1 enabled)")
    private Integer autoUpdate;

    @Schema(description = "Most recent conversation time")
    private String recentChatTime;

    @Schema(description = "Last connection timestamp (milliseconds)", type = "string", example = "1783689702000")
    private Long lastConnectedAtTimestamp;

    @Schema(description = "Binding timestamp (milliseconds)", type = "string", example = "1783689702000")
    private Long createDateTimestamp;

    @Schema(description = "Binding time (compatibility field; use createDateTimestamp)", deprecated = true)
    @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd HH:mm:ss", timezone = "UTC")
    private Date createDate;

}
