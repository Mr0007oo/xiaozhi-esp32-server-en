package xiaozhi.testsupport;

import java.io.IOException;
import java.sql.Connection;
import java.sql.DriverManager;
import java.time.Duration;

import org.junit.jupiter.api.Assumptions;
import org.springframework.boot.env.YamlPropertySourceLoader;
import org.springframework.core.env.ConfigurableEnvironment;
import org.springframework.core.env.PropertySource;
import org.springframework.core.env.PropertySourcesPropertyResolver;
import org.springframework.core.env.StandardEnvironment;
import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.Resource;

import io.lettuce.core.RedisClient;
import io.lettuce.core.RedisURI;
import io.lettuce.core.api.StatefulRedisConnection;
import lombok.extern.slf4j.Slf4j;

/**
 * Several @SpringBootTest cases require live MySQL and Redis connections. When those dependencies are not
 * running locally, skip the whole test class rather than producing unreadable context-start failures.
 * In CI, the dependencies must be available; if they cannot be reached, fail the build.
 */
@Slf4j
public final class IntegrationTestEnvironment {

    /** The integration-test configuration file is the same configuration set read by the application */
    private static final String[] CONFIG_FILES = {"application.yml", "application-dev.yml"};

    private static Boolean available;
    private static String problem;

    private IntegrationTestEnvironment() {
    }

    /**
     * Place this in @BeforeAll for test classes that connect to databases.
     * Skip the test class when local dependencies are missing; fail in CI if they are missing.
     */
    public static void requireDatabaseAndRedis() {
        String issue = probe();
        if (issue == null) {
            return;
        }
        if (isCi()) {
            throw new IllegalStateException(
                    "In CI, " + issue + "; these integration tests must run and cannot be skipped");
        }
        log.warn("Skipping integration tests that depend on MySQL and Redis: {}", issue);
        Assumptions.assumeTrue(false, issue);
    }

    /** GitHub Actions sets CI=true */
    public static boolean isCi() {
        String value = System.getenv("CI");
        if (value == null) {
            return false;
        }
        String trimmed = value.trim();
        return !trimmed.isEmpty() && !"false".equalsIgnoreCase(trimmed);
    }

    /**
     * Get the current configuration data-source address.
     * When a test needs to switch connection time zones without changing the configuration file,
     * the test uses this address and appends the required parameters.
     */
    public static String resolveDatasourceUrl() {
        PropertySourcesPropertyResolver resolver = resolver();
        return firstNonBlank(resolver.getProperty("spring.datasource.druid.url", ""),
                resolver.getProperty("spring.datasource.url", ""));
    }

    /** Return null when dependencies are complete; otherwise return what is missing */
    static synchronized String probe() {
        if (available != null) {
            return problem;
        }
        PropertySourcesPropertyResolver resolver = resolver();
        StringBuilder issues = new StringBuilder();

        String url = resolveDatasourceUrl();
        String username = firstNonBlank(resolver.getProperty("spring.datasource.druid.username", ""),
                resolver.getProperty("spring.datasource.username", ""));
        String password = firstNonBlank(resolver.getProperty("spring.datasource.druid.password", ""),
                resolver.getProperty("spring.datasource.password", ""));
        if (url.isBlank()) {
            issues.append("Data source address not found in configuration;");
        } else {
            try {
                DriverManager.setLoginTimeout(5);
                try (Connection connection = DriverManager.getConnection(url, username, password)) {
                    connection.isValid(3);
                }
            } catch (Exception e) {
                issues.append("Cannot connect to MySQL (").append(e.getMessage()).append(");");
            }
        }

        String redisHost = resolver.getProperty("spring.data.redis.host", "localhost");
        int redisPort = resolver.getProperty("spring.data.redis.port", Integer.class, 6379);
        String redisPassword = resolver.getProperty("spring.data.redis.password", "");
        try {
            RedisURI.Builder builder = RedisURI.builder()
                    .withHost(redisHost)
                    .withPort(redisPort)
                    .withTimeout(Duration.ofSeconds(3));
            if (redisPassword != null && !redisPassword.isBlank()) {
                builder.withPassword(redisPassword.toCharArray());
            }
            RedisClient client = RedisClient.create(builder.build());
            try {
                StatefulRedisConnection<String, String> connection = client.connect();
                connection.sync().ping();
                connection.close();
            } finally {
                client.shutdown();
            }
        } catch (Exception e) {
            issues.append("Cannot connect to Redis (").append(e.getMessage()).append(");");
        }

        if (issues.length() == 0) {
            available = Boolean.TRUE;
            problem = null;
        } else {
            available = Boolean.FALSE;
            problem = issues.toString();
        }
        return problem;
    }

    /** Read the application configuration; command-line -D parameters have higher priority, matching application behavior */
    private static PropertySourcesPropertyResolver resolver() {
        ConfigurableEnvironment environment = new StandardEnvironment();
        YamlPropertySourceLoader loader = new YamlPropertySourceLoader();
        for (String name : CONFIG_FILES) {
            Resource resource = new ClassPathResource(name);
            if (!resource.exists()) {
                continue;
            }
            try {
                for (PropertySource<?> source : loader.load(name, resource)) {
                    environment.getPropertySources().addLast(source);
                }
            } catch (IOException e) {
                log.warn("Failed to read configuration {}: {}", name, e.getMessage());
            }
        }
        return new PropertySourcesPropertyResolver(environment.getPropertySources());
    }

    private static String firstNonBlank(String first, String second) {
        return first != null && !first.isBlank() ? first : (second == null ? "" : second);
    }
}
