#pragma once

#include <string>
#include <map>
#include <optional>

namespace core {

std::string hash_password(const std::string& raw);
bool verify_password(const std::string& raw, const std::string& hashed);

std::string create_user_token(int user_id, const std::string& username);
std::string create_admin_token();

std::optional<std::map<std::string, std::string>> decode_token(const std::string& token);

bool verify_admin_token(const std::string& token);
bool verify_user_token(const std::string& token);

std::optional<std::map<std::string, std::string>> get_current_user(const std::string& token);

} // namespace core