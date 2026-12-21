package xiaozhi.common.utils;

import java.text.ParseException;
import java.text.SimpleDateFormat;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.Date;

/**
 * Date utilities
 * Copyright (c) Renren Open Source. All rights reserved.
 * Website: https://www.renren.io
 */
public class DateUtils {
    /**
     * Date format (yyyy-MM-dd)
     */
    public final static String DATE_PATTERN = "yyyy-MM-dd";
    /**
     * Date-time format (yyyy-MM-dd HH:mm:ss)
     */
    public final static String DATE_TIME_PATTERN = "yyyy-MM-dd HH:mm:ss";
    public final static String DATE_TIME_MILLIS_PATTERN = "yyyy-MM-dd HH:mm:ss.SSS";


    /**
     * Format a date using yyyy-MM-dd
     *
     * @param date date to format
     * @return formatted date in yyyy-MM-dd format
     */
    public static String format(Date date) {
        return format(date, DATE_PATTERN);
    }

    /**
     * Format a date using the specified pattern
     *
     * @param date    date to format
     * @param pattern format pattern, such as DateUtils.DATE_TIME_PATTERN
     * @return formatted date in yyyy-MM-dd format
     */
    public static String format(Date date, String pattern) {
        if (date != null) {
            SimpleDateFormat df = new SimpleDateFormat(pattern);
            return df.format(date);
        }
        return null;
    }

    /**
     * Parse a date
     *
     * @param date    date string to parse
     * @param pattern format pattern, such as DateUtils.DATE_TIME_PATTERN
     * @return parsed Date
     */
    public static Date parse(String date, String pattern) {
        try {
            return new SimpleDateFormat(pattern).parse(date);
        } catch (ParseException e) {
            e.printStackTrace();
        }
        return null;
    }


    public static String getDateTimeNow() {
        return getDateTimeNow(DATE_TIME_PATTERN);
    }

    public static String getDateTimeNow(String pattern) {
        return format(new Date(), pattern);
    }

    public static String millsToSecond(long mills) {
        return String.format("%.3f", mills / 1000.0);
    }

    /**
     * Get a short relative-time string: "just now" for under 10 seconds, then seconds, minutes, or hours ago; after one week, return the full date and time.
     * @param date
     * @return
     */
    public static String getShortTime(Date date) {
        if (date == null) {
            return null;
        }
        // Convert Date to Instant
        LocalDateTime localDateTime = date.toInstant()
                // Get the system's default time zone
                .atZone(ZoneId.systemDefault())
                // Convert to LocalDateTime
                .toLocalDateTime();
        // Current time
        LocalDateTime now = LocalDateTime.now();
        // Time difference in seconds
        long secondsBetween = ChronoUnit.SECONDS.between(localDateTime, now);

        if (secondsBetween <= 10) {
            return "Just now";
        } else if (secondsBetween < 60) {
            return secondsBetween + " seconds ago";
        } else if (secondsBetween < 60 * 60) {
            return secondsBetween / 60 + " minutes ago";
        } else if (secondsBetween < 86400) {
            return secondsBetween / 3600 + " hours ago";
        } else if (secondsBetween < 604800) {
            return secondsBetween / 86400 + " days ago";
        } else {
            // After one week, show the full date and time
            return format(date,DATE_TIME_PATTERN);
        }
    }
}
