#pragma once

#include <vector>
#include <map>
#include <string>
#include <optional>

namespace apps::admin_app::service {

std::optional<std::map<std::string, std::string>> admin_login(const std::string& username, const std::string& password);

std::vector<std::string> get_all_tables();
std::vector<std::map<std::string, std::string>> get_table_columns(const std::string& table);
std::vector<std::map<std::string, std::string>> get_table_data(const std::string& table, std::optional<int> province_id);

int update_record(const std::string& table, int record_id, const std::map<std::string, std::string>& data);
int delete_record(const std::string& table, int record_id);
int insert_record(const std::string& table, const std::map<std::string, std::string>& data);

std::map<std::string, int> get_online_config();
void update_site_config(const std::string& key, const std::string& value);

std::vector<std::map<std::string, std::string>> get_admins();
int create_admin(const std::string& username, const std::string& password);
int delete_admin(int admin_id);

std::vector<std::map<std::string, std::string>> get_provinces();
std::vector<std::map<std::string, std::string>> get_cities_by_province(int province_id);

} // namespace apps::admin_app::service