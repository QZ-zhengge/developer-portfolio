#pragma once

#include <string>
#include <map>

namespace core {

std::map<std::string, std::string> send_verify_code(const std::string& phone, const std::string& code);

} // namespace core