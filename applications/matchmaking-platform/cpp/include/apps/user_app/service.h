#pragma once

#include <vector>
#include <map>
#include <string>
#include <optional>

namespace apps::user_app::service {

void create_verify_code(const std::string& phone, const std::string& code);
bool consume_verify_code(const std::string& phone, const std::string& code);

std::optional<std::map<std::string, std::string>> get_user_by_phone(const std::string& phone);
std::optional<std::map<std::string, std::string>> get_user_by_id(int user_id);
int create_user(const std::string& username, const std::string& phone);

std::vector<std::map<std::string, std::string>> get_all_provinces();
std::vector<std::map<std::string, std::string>> get_cities_by_province(int province_id);
std::vector<std::map<std::string, std::string>> get_available_cities();

int create_order(int user_id, const std::string& region, std::optional<int> city_id);
std::optional<std::map<std::string, std::string>> get_order_by_id(int order_id);
void update_order_paid(int order_id);
std::vector<std::map<std::string, std::string>> get_user_orders(int user_id);

std::vector<std::map<std::string, std::string>> get_random_fake_agents(int count);
std::optional<std::map<std::string, std::string>> get_agent_by_city(int city_id);

std::map<std::string, int> get_online_config();
void update_site_config(const std::string& key, const std::string& value);

void record_login(int user_id, bool is_new);

std::map<std::string, std::string> get_agreement();

} // namespace apps::user_app::service