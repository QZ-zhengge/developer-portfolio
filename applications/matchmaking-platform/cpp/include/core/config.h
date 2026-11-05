#pragma once

#include <string>
#include <vector>
#include <optional>

namespace core {

extern std::string MYSQL_HOST;
extern int MYSQL_PORT;
extern std::string MYSQL_USER;
extern std::string MYSQL_PASSWORD;
extern std::string MYSQL_DB;

extern std::string SECRET_KEY;
extern std::string ALGORITHM;
extern int USER_TOKEN_EXPIRE_MINUTES;
extern int ADMIN_TOKEN_EXPIRE_HOURS;

struct HardcodedAdmin {
    std::string username;
    std::string password_hash;
};

extern HardcodedAdmin HARDCODED_ADMIN;

extern std::string SMS_ACCESS_KEY_ID;
extern std::string SMS_ACCESS_KEY_SECRET;
extern std::string SMS_SIGN_NAME;
extern std::string SMS_TEMPLATE_CODE;
extern std::string SMS_REGION_ID;

extern std::vector<std::string> CORS_ORIGINS;

extern int ONLINE_MIN;
extern int ONLINE_MAX;
extern int ONLINE_COUNT;

extern int DEFAULT_PORT;
extern int ADMIN_PORT;

extern std::string PROJECT_ROOT;

std::string static_dir();
std::string uploads_dir();
std::string user_app_static_dir();
std::string admin_app_static_dir();

std::vector<std::string> validate_config();

void init_config();

} // namespace core