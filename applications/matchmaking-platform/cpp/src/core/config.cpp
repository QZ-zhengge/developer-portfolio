#include "core/config.h"

#include <cstdlib>
#include <filesystem>

namespace core {

std::string MYSQL_HOST;
int MYSQL_PORT;
std::string MYSQL_USER;
std::string MYSQL_PASSWORD;
std::string MYSQL_DB;

std::string SECRET_KEY;
std::string ALGORITHM;
int USER_TOKEN_EXPIRE_MINUTES;
int ADMIN_TOKEN_EXPIRE_HOURS;

HardcodedAdmin HARDCODED_ADMIN;

std::string SMS_ACCESS_KEY_ID;
std::string SMS_ACCESS_KEY_SECRET;
std::string SMS_SIGN_NAME;
std::string SMS_TEMPLATE_CODE;
std::string SMS_REGION_ID;

std::vector<std::string> CORS_ORIGINS;

int ONLINE_MIN;
int ONLINE_MAX;
int ONLINE_COUNT;

int DEFAULT_PORT;
int ADMIN_PORT;

std::string PROJECT_ROOT;

std::string get_env_or_default(const char* name, const std::string& def) {
    const char* val = std::getenv(name);
    return val ? val : def;
}

int get_env_or_default_int(const char* name, int def) {
    const char* val = std::getenv(name);
    return val ? std::stoi(val) : def;
}

std::string _get_project_root() {
    return std::filesystem::absolute(std::filesystem::path(__FILE__).parent_path().parent_path().parent_path()).string();
}

void init_config() {
    PROJECT_ROOT = _get_project_root();
    
    MYSQL_HOST = get_env_or_default("MYSQL_HOST", "192.0.2.1");
    MYSQL_PORT = get_env_or_default_int("MYSQL_PORT", 3306);
    MYSQL_USER = get_env_or_default("MYSQL_USER", "root");
    MYSQL_PASSWORD = get_env_or_default("MYSQL_PASSWORD", "Dr@20250611");
    MYSQL_DB = get_env_or_default("MYSQL_DB", "match_db");
    
    SECRET_KEY = get_env_or_default("SECRET_KEY", "change-me-in-production");
    ALGORITHM = "HS256";
    USER_TOKEN_EXPIRE_MINUTES = get_env_or_default_int("USER_TOKEN_EXPIRE_MINUTES", 30);
    ADMIN_TOKEN_EXPIRE_HOURS = get_env_or_default_int("ADMIN_TOKEN_EXPIRE_HOURS", 24);
    
    HARDCODED_ADMIN.username = "admin";
    HARDCODED_ADMIN.password_hash = get_env_or_default(
        "ADMIN_PASSWORD_HASH",
        "$pbkdf2-sha256$29000$KiVkrHWOcW5t7T1HiJHy3g$IaT.eJ019jtGOf9JamTOBc9pE08gAEdpQ5n.HyKSYGI"
    );
    
    SMS_ACCESS_KEY_ID = get_env_or_default("SMS_ACCESS_KEY_ID", "LTAI5t5iGtnF2AAozovroZPm");
    SMS_ACCESS_KEY_SECRET = get_env_or_default("SMS_ACCESS_KEY_SECRET", "7Tu76PVDsnJfjQs4ieCkVQeVx9xuPZ");
    SMS_SIGN_NAME = get_env_or_default("SMS_SIGN_NAME", "动融体育科技有限公司");
    SMS_TEMPLATE_CODE = get_env_or_default("SMS_TEMPLATE_CODE", "SMS_505670015");
    SMS_REGION_ID = get_env_or_default("SMS_REGION_ID", "cn-hangzhou");
    
    std::string cors_str = get_env_or_default("CORS_ORIGINS", "*");
    size_t pos = 0;
    while (pos < cors_str.size()) {
        size_t end = cors_str.find(',', pos);
        if (end == std::string::npos) end = cors_str.size();
        CORS_ORIGINS.push_back(cors_str.substr(pos, end - pos));
        pos = end + 1;
    }
    
    ONLINE_MIN = get_env_or_default_int("ONLINE_MIN", 1000);
    ONLINE_MAX = get_env_or_default_int("ONLINE_MAX", 5000);
    ONLINE_COUNT = get_env_or_default_int("ONLINE_COUNT", 3000);
    
    DEFAULT_PORT = get_env_or_default_int("DEFAULT_PORT", 8080);
    ADMIN_PORT = get_env_or_default_int("ADMIN_PORT", 8010);
}

std::string static_dir() {
    return std::filesystem::path(PROJECT_ROOT) / "frontend";
}

std::string uploads_dir() {
    std::filesystem::path path = std::filesystem::path(PROJECT_ROOT) / "uploads";
    std::filesystem::create_directories(path);
    return path.string();
}

std::string user_app_static_dir() {
    std::filesystem::path path = std::filesystem::path(static_dir()) / "user_app";
    std::filesystem::create_directories(path);
    return path.string();
}

std::string admin_app_static_dir() {
    std::filesystem::path path = std::filesystem::path(static_dir()) / "admin_app";
    std::filesystem::create_directories(path);
    return path.string();
}

std::vector<std::string> validate_config() {
    std::vector<std::string> errors;
    if (SMS_ACCESS_KEY_ID.empty()) {
        errors.push_back("SMS_ACCESS_KEY_ID");
    }
    if (SMS_ACCESS_KEY_SECRET.empty()) {
        errors.push_back("SMS_ACCESS_KEY_SECRET");
    }
    if (SECRET_KEY == "change-me-in-production") {
        errors.push_back("SECRET_KEY (请在生产环境修改)");
    }
    return errors;
}

} // namespace core