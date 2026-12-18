package com.career.repository;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.jdbc.support.KeyHolder;
import org.springframework.stereotype.Repository;

import java.sql.PreparedStatement;
import java.sql.Statement;
import java.util.List;
import java.util.Map;

/** Small parameterized-query helper for the legacy reporting tables not covered by JPA aggregates. */
@Repository
public class SqlAccess {
    private static final Logger log = LoggerFactory.getLogger(SqlAccess.class);
    private final JdbcTemplate jdbc;
    public SqlAccess(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public List<Map<String, Object>> list(String sql, Object... args) {
        try {
            return jdbc.queryForList(sql, args);
        } catch (DataAccessException ex) {
            logDatabaseError("list", sql, ex);
            throw ex;
        }
    }

    public Map<String, Object> one(String sql, Object... args) {
        List<Map<String, Object>> rows = list(sql, args);
        return rows.isEmpty() ? null : rows.get(0);
    }

    public int update(String sql, Object... args) {
        try {
            return jdbc.update(sql, args);
        } catch (DataAccessException ex) {
            logDatabaseError("update", sql, ex);
            throw ex;
        }
    }

    public int[] batchUpdate(String sql, List<Object[]> batchArgs) {
        if (batchArgs == null || batchArgs.isEmpty()) {
            return new int[0];
        }
        try {
            return jdbc.batchUpdate(sql, batchArgs);
        } catch (DataAccessException ex) {
            logDatabaseError("batchUpdate", sql, ex);
            throw ex;
        }
    }

    public long insert(String sql, Object... args) {
        try {
            KeyHolder holder = new GeneratedKeyHolder();
            jdbc.update(connection -> {
                PreparedStatement statement = connection.prepareStatement(sql, Statement.RETURN_GENERATED_KEYS);
                for (int i = 0; i < args.length; i++) statement.setObject(i + 1, args[i]);
                return statement;
            }, holder);
            return extractGeneratedKey(holder);
        } catch (DataAccessException ex) {
            logDatabaseError("insert", sql, ex);
            throw ex;
        }
    }

    private static long extractGeneratedKey(KeyHolder holder) {
        Map<String, Object> keys = holder.getKeys();
        if (keys != null && !keys.isEmpty()) {
            for (String preferred : List.of("id", "ID", "GENERATED_KEY", "generated_key")) {
                if (keys.get(preferred) instanceof Number num) {
                    return num.longValue();
                }
            }
            for (Object value : keys.values()) {
                if (value instanceof Number num) {
                    return num.longValue();
                }
            }
            return 0;
        }
        Number key = holder.getKey();
        return key == null ? 0 : key.longValue();
    }

    public long count(String sql, Object... args) {
        try {
            Long result = jdbc.queryForObject(sql, Long.class, args);
            return result == null ? 0 : result;
        } catch (DataAccessException ex) {
            logDatabaseError("count", sql, ex);
            throw ex;
        }
    }

    private void logDatabaseError(String operation, String sql, DataAccessException ex) {
        String snippet = sql == null ? "" : sql.replaceAll("\\s+", " ").trim();
        if (snippet.length() > 120) {
            snippet = snippet.substring(0, 120) + "...";
        }
        log.error("Database {} failure [{}]: {}", operation, snippet, ex.getMostSpecificCause().getMessage());
    }
}
