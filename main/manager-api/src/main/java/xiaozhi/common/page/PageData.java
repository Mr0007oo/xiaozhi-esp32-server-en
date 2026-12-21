package xiaozhi.common.page;

import java.io.Serializable;
import java.util.List;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

/**
 * Pagination utilities
 * Copyright (c) Renren Open Source. All rights reserved.
 * Website: https://www.renren.io
 */
@Data
@Schema(description = "Paginated data")
public class PageData<T> implements Serializable {
    @Schema(description = "Total number of records")
    private int total;

    @Schema(description = "List data")
    private List<T> list;

    /**
     * Create a page
     *
     * @param list  list data
     * @param total total number of records
     */
    public PageData(List<T> list, long total) {
        this.list = list;
        this.total = (int) total;
    }
}