#include "apps/admin_app/service.h"
#include "core/database.h"
#include "core/security.h"
#include "core/config.h"

namespace apps::admin_app::service {

std::optional<std::map<std::string, std::string>> admin_login(const std::string& username, const std::string& password) {
    if (username == core::HARDCODED_ADMIN.username) {
        if (core::verify_password(password, core::HARDCODED_ADMIN.password_hash)) {
            return {
                {"access_token", core::create_admin_token()},
                {"username", username}
            };
        }
    }
    
    auto conn = core::get_sync_conn();
    auto admin = conn->query_one(
        "SELECT * FROM `admins` WHERE `username` = %s",
        {username}
    );
    
    if (admin && core::verify_password(password, admin->at("password_hash"))) {
        return {
            {"access_token", core::create_admin_token()},
            {"username", username}
        };
    }
    
    return std::nullopt;
}

std::vector<std::string> get_all_tables() {
    auto conn = core::get_sync_conn();
    auto result = conn->query("SHOW TABLES");
    
    std::vector<std::string> tables;
    for (const auto& row : result) {
        for (const auto& [key, value] : row) {
            tables.push_back(value);
        }
    }
    
    return tables;
}

std::vector<std::map<std::string, std::string>> get_table_columns(const std::string& table) {
    auto conn = core::get_sync_conn();
    return conn->query("SHOW COLUMNS FROM `" + table + "`");
}

std::vector<std::map<std::string, std::string>> get_table_data(const std::string& table, std::optional<int> province_id) {
    auto conn = core::get_sync_conn();
    
    if (table == "cities" && province_id) {
        return conn->query(
            "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
            {std::to_string(*province_id)}
        );
    }
    
    return conn->query("SELECT * FROM `" + table + "` LIMIT 500");
}

int update_record(const std::string& table, int record_id, const std::map<std::string, std::string>& data) {
    auto data_copy = data;
    
    if (data_copy.count("password")) {
        data_copy["password_hash"] = core::hash_password(data_copy["password"]);
        data_copy.erase("password");
    } else if (data_copy.count("password_hash") && 
               !data_copy["password_hash"].empty() && 
               data_copy["password_hash"][0] != '$') {
        data_copy["password_hash"] = core::hash_password(data_copy["password_hash"]);
    }
    
    auto conn = core::get_sync_conn();
    
    std::string clause;
    std::vector<std::string> values;
    
    for (const auto& [key, value] : data_copy) {
        if (!clause.empty()) {
            clause += ", ";
        }
        clause += "`" + key + "` = %s";
        values.push_back(value);
    }
    
    values.push_back(std::to_string(record_id));
    
    conn->execute(
        "UPDATE `" + table + "` SET " + clause + " WHERE `id` = %s",
        values
    );
    
    return conn->affected_rows();
}

int delete_record(const std::string& table, int record_id) {
    auto conn = core::get_sync_conn();
    conn->execute("DELETE FROM `" + table + "` WHERE `id` = %s", {std::to_string(record_id)});
    return conn->affected_rows();
}

int insert_record(const std::string& table, const std::map<std::string, std::string>& data) {
    auto data_copy = data;
    
    if (data_copy.count("password")) {
        data_copy["password_hash"] = core::hash_password(data_copy["password"]);
        data_copy.erase("password");
    }
    
    auto conn = core::get_sync_conn();
    
    std::string cols;
    std::string marks;
    std::vector<std::string> values;
    
    for (const auto& [key, value] : data_copy) {
        if (!cols.empty()) {
            cols += ", ";
            marks += ", ";
        }
        cols += "`" + key + "`";
        marks += "%s";
        values.push_back(value);
    }
    
    conn->execute(
        "INSERT INTO `" + table + "` (" + cols + ") VALUES (" + marks + ")",
        values
    );
    
    return conn->last_insert_id();
}

std::map<std::string, int> get_online_config() {
    auto conn = core::get_sync_conn();
    auto result = conn->query("SELECT config_key, config_value FROM `site_config`");
    
    std::map<std::string, int> cfg;
    for (const auto& row : result) {
        cfg[row.at("config_key")] = std::stoi(row.at("config_value"));
    }
    
    return {
        {"online_min", cfg.count("online_min") ? cfg["online_min"] : 1000},
        {"online_max", cfg.count("online_max") ? cfg["online_max"] : 5000},
        {"online_count", cfg.count("online_count") ? cfg["online_count"] : 3000}
    };
}

void update_site_config(const std::string& key, const std::string& value) {
    auto conn = core::get_sync_conn();
    conn->execute(
        "UPDATE `site_config` SET `config_value` = %s WHERE `config_key` = %s",
        {value, key}
    );
}

std::vector<std::map<std::string, std::string>> get_admins() {
    auto conn = core::get_sync_conn();
    return conn->query("SELECT id, username, created_at FROM `admins` ORDER BY id");
}

int create_admin(const std::string& username, const std::string& password) {
    auto conn = core::get_sync_conn();
    
    auto existing = conn->query_one(
        "SELECT id FROM `admins` WHERE `username` = %s",
        {username}
    );
    
    if (existing) {
        throw std::runtime_error("用户名已存在");
    }
    
    std::string password_hash = core::hash_password(password);
    
    conn->execute(
        "INSERT INTO `admins` (`username`, `password_hash`) VALUES (%s, %s)",
        {username, password_hash}
    );
    
    return conn->last_insert_id();
}

int delete_admin(int admin_id) {
    auto conn = core::get_sync_conn();
    conn->execute("DELETE FROM `admins` WHERE `id` = %s", {std::to_string(admin_id)});
    return conn->affected_rows();
}

std::vector<std::map<std::string, std::string>> get_provinces() {
    auto conn = core::get_sync_conn();
    return conn->query("SELECT * FROM `provinces` ORDER BY id");
}

std::vector<std::map<std::string, std::string>> get_cities_by_province(int province_id) {
    auto conn = core::get_sync_conn();
    return conn->query(
        "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
        {std::to_string(province_id)}
    );
}

} // namespace apps::admin_app::service