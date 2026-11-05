#include "apps/user_app/service.h"
#include "core/database.h"
#include "core/security.h"

#include <random>
#include <chrono>

namespace apps::user_app::service {

void create_verify_code(const std::string& phone, const std::string& code) {
    auto conn = core::get_pool();
    conn->execute("DELETE FROM `verify_codes` WHERE `phone` = %s", {phone});
    conn->execute("INSERT INTO `verify_codes` (`phone`, `code`) VALUES (%s, %s)", {phone, code});
}

bool consume_verify_code(const std::string& phone, const std::string& code) {
    auto conn = core::get_pool();
    auto record = conn->query_one(
        "SELECT * FROM `verify_codes` WHERE `phone` = %s AND `code` = %s AND `used` = 0",
        {phone, code}
    );
    if (!record) {
        return false;
    }
    conn->execute("UPDATE `verify_codes` SET `used` = 1 WHERE `id` = %s", {(*record)["id"]});
    return true;
}

std::optional<std::map<std::string, std::string>> get_user_by_phone(const std::string& phone) {
    auto conn = core::get_pool();
    return conn->query_one("SELECT * FROM `users` WHERE `phone` = %s", {phone});
}

std::optional<std::map<std::string, std::string>> get_user_by_id(int user_id) {
    auto conn = core::get_pool();
    return conn->query_one("SELECT * FROM `users` WHERE `id` = %s", {std::to_string(user_id)});
}

int create_user(const std::string& username, const std::string& phone) {
    std::string password_hash = core::hash_password("phone_" + phone + "_default");
    auto conn = core::get_pool();
    conn->execute(
        "INSERT INTO `users` (`username`, `phone`, `password_hash`) VALUES (%s, %s, %s)",
        {username, phone, password_hash}
    );
    return conn->last_insert_id();
}

std::vector<std::map<std::string, std::string>> get_all_provinces() {
    auto conn = core::get_pool();
    return conn->query("SELECT * FROM `provinces` ORDER BY id");
}

std::vector<std::map<std::string, std::string>> get_cities_by_province(int province_id) {
    auto conn = core::get_pool();
    return conn->query(
        "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
        {std::to_string(province_id)}
    );
}

std::vector<std::map<std::string, std::string>> get_available_cities() {
    auto conn = core::get_pool();
    return conn->query(R"(
        SELECT DISTINCT c.id, c.name, c.province_id, p.name as province_name
        FROM cities c
        LEFT JOIN provinces p ON c.province_id = p.id
        INNER JOIN agents a ON a.city_id = c.id AND a.status = 'active'
        ORDER BY p.name, c.name
    )");
}

int create_order(int user_id, const std::string& region, std::optional<int> city_id) {
    auto conn = core::get_pool();
    std::string sql = "INSERT INTO `orders` (`user_id`, `region`, `city_id`, `status`) VALUES (%s, %s, %s, 'pending')";
    std::vector<std::string> params = {
        std::to_string(user_id),
        region,
        city_id ? std::to_string(*city_id) : ""
    };
    conn->execute(sql, params);
    return conn->last_insert_id();
}

std::optional<std::map<std::string, std::string>> get_order_by_id(int order_id) {
    auto conn = core::get_pool();
    return conn->query_one("SELECT * FROM `orders` WHERE `id` = %s", {std::to_string(order_id)});
}

void update_order_paid(int order_id) {
    auto conn = core::get_pool();
    conn->execute("UPDATE `orders` SET `status` = 'paid' WHERE `id` = %s", {std::to_string(order_id)});
}

std::vector<std::map<std::string, std::string>> get_user_orders(int user_id) {
    auto conn = core::get_pool();
    return conn->query(
        "SELECT * FROM `orders` WHERE `user_id` = %s ORDER BY id DESC",
        {std::to_string(user_id)}
    );
}

std::vector<std::map<std::string, std::string>> get_random_fake_agents(int count) {
    auto conn = core::get_pool();
    return conn->query("SELECT * FROM `fake_agents` ORDER BY RAND() LIMIT " + std::to_string(count));
}

std::optional<std::map<std::string, std::string>> get_agent_by_city(int city_id) {
    auto conn = core::get_pool();
    return conn->query_one(
        "SELECT * FROM `agents` WHERE `city_id` = %s AND `status` = 'active' LIMIT 1",
        {std::to_string(city_id)}
    );
}

std::map<std::string, int> get_online_config() {
    auto conn = core::get_pool();
    auto result = conn->query(R"(
        SELECT config_key, config_value FROM `site_config`
        WHERE config_key IN ('online_min','online_max','online_count')
    )");
    
    std::map<std::string, int> cfg;
    for (const auto& row : result) {
        cfg[row.at("config_key")] = std::stoi(row.at("config_value"));
    }
    
    return {
        {"min", cfg.count("online_min") ? cfg["online_min"] : 1000},
        {"max", cfg.count("online_max") ? cfg["online_max"] : 5000},
        {"count", cfg.count("online_count") ? cfg["online_count"] : 3000}
    };
}

void update_site_config(const std::string& key, const std::string& value) {
    auto conn = core::get_pool();
    conn->execute(
        "UPDATE `site_config` SET `config_value` = %s WHERE `config_key` = %s",
        {value, key}
    );
}

void record_login(int user_id, bool is_new) {
    auto conn = core::get_pool();
    std::string first_register = is_new ? "NOW()" : "NULL";
    conn->execute(
        "INSERT INTO `user_login_stats` (`user_id`, `first_register_time`) VALUES (%s, " + first_register + ")",
        {std::to_string(user_id)}
    );
}

std::map<std::string, std::string> get_agreement() {
    auto conn = core::get_sync_conn();
    auto row = conn->query_one("SELECT content, updated_at FROM agreement ORDER BY id DESC LIMIT 1");
    
    if (row) {
        return {
            {"content", row->at("content")},
            {"updated_at", row->at("updated_at")}
        };
    }
    return {{"content", ""}, {"updated_at", ""}};
}

} // namespace apps::user_app::service