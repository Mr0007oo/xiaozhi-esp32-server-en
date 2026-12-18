package xiaozhi.modules.sys.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Min;
import lombok.Data;

/**
 * DTO for administrator user-list pagination parameters
 * 
 * @author zjy
 * @since 2025-3-21
 */
@Data
@Schema(description = "Administrator user-list pagination parameters")
public class AdminPageUserDTO {

    @Schema(description = "Mobile number")
    private String mobile;

    @Schema(description = "Page number")
    @Min(value = 0, message = "{sort.number}")
    private String page;

    @Schema(description = "Number of rows to display")
    @Min(value = 0, message = "{sort.number}")
    private String limit;
}
