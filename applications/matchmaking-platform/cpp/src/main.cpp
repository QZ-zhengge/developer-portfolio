#include "core/config.h"
#include "core/database.h"
#include "apps/web_app/router.h"
#include "apps/user_app/router.h"
#include "apps/admin_app/router.h"

#include <crow.h>
#include <filesystem>
#include <fstream>
#include <random>
#include <sys/stat.h>

#ifdef _WIN32
#include <windows.h>
#include <direct.h>
#define mkdir(path, mode) _mkdir(path)
#endif

namespace {

std::string _base() {
    return core::PROJECT_ROOT;
}

std::string _frontend_dir() {
    return std::filesystem::path(_base()) / "frontend";
}

std::string _uploads_dir() {
    std::filesystem::path path = std::filesystem::path(_base()) / "uploads";
    std::filesystem::create_directories(path);
    return path.string();
}

bool file_exists(const std::string& path) {
    struct stat buffer;
    return (stat(path.c_str(), &buffer) == 0);
}

} // namespace

int main(int argc, char* argv[]) {
    core::init_config();
    
    crow::SimpleApp app;
    
    app.loglevel(crow::LogLevel::INFO);
    
    CROW_MIDDLEWARE(app, crow::CORSHandler)
    .global()
    .allow_credentials()
    .allow_methods("GET,POST,PUT,DELETE,OPTIONS")
    .allow_headers("*");
    
    apps::web_app::register_routes(app);
    apps::user_app::register_routes(app);
    apps::admin_app::register_routes(app);
    
    CROW_ROUTE(app, "/static/<path>")
    ([](const std::string& path) {
        std::string safe = path;
        size_t pos = safe.find("\\");
        while (pos != std::string::npos) {
            safe.replace(pos, 1, "/");
            pos = safe.find("\\");
        }
        
        std::filesystem::path user_path = std::filesystem::path(_frontend_dir()) / "user_app" / safe;
        if (file_exists(user_path.string())) {
            std::ifstream file(user_path, std::ios::binary);
            if (!file) {
                return crow::response(404, "Not Found");
            }
            std::string data((std::istreambuf_iterator<char>(file)),
                            std::istreambuf_iterator<char>());
            return crow::response(data, "application/octet-stream");
        }
        
        std::filesystem::path admin_path = std::filesystem::path(_frontend_dir()) / "admin_app" / safe;
        if (file_exists(admin_path.string())) {
            std::ifstream file(admin_path, std::ios::binary);
            if (!file) {
                return crow::response(404, "Not Found");
            }
            std::string data((std::istreambuf_iterator<char>(file)),
                            std::istreambuf_iterator<char>());
            return crow::response(data, "application/octet-stream");
        }
        
        std::filesystem::path public_path = std::filesystem::path(_frontend_dir()) / "public" / safe;
        if (file_exists(public_path.string())) {
            std::ifstream file(public_path, std::ios::binary);
            if (!file) {
                return crow::response(404, "Not Found");
            }
            std::string data((std::istreambuf_iterator<char>(file)),
                            std::istreambuf_iterator<char>());
            return crow::response(data, "application/octet-stream");
        }
        
        return crow::response(404, "Not Found");
    });

    CROW_ROUTE(app, "/uploads/<path>")
    ([](const std::string& path) {
        std::string safe = path;
        size_t pos = safe.find("\\");
        while (pos != std::string::npos) {
            safe.replace(pos, 1, "/");
            pos = safe.find("\\");
        }
        
        std::filesystem::path upload_path = std::filesystem::path(_uploads_dir()) / safe;
        if (file_exists(upload_path.string())) {
            std::ifstream file(upload_path, std::ios::binary);
            if (!file) {
                return crow::response(404, "Not Found");
            }
            std::string data((std::istreambuf_iterator<char>(file)),
                            std::istreambuf_iterator<char>());
            return crow::response(data, "application/octet-stream");
        }
        
        return crow::response(404, "Not Found");
    });

    try {
        core::init_pool();
        std::cout << "[app] 数据库连接池初始化完成" << std::endl;
    } catch (const std::exception& e) {
        std::cerr << "[app] 数据库连接池初始化失败: " << e.what() << std::endl;
        return 1;
    }
    
    int port = core::DEFAULT_PORT;
    
    std::cout << "===============================================" << std::endl;
    std::cout << "  动融配对平台 v2.0  (端口 " << port << ")" << std::endl;
    std::cout << "===============================================" << std::endl;
    std::cout << "  首页:     http://localhost:" << port << "/" << std::endl;
    std::cout << "  用户端:   http://localhost:" << port << "/user" << std::endl;
    std::cout << "  管理端:   http://localhost:" << port << "/admin" << std::endl;
    std::cout << "  默认管理员: admin / guojiaqi" << std::endl;
    std::cout << "-----------------------------------------------" << std::endl;
    
    app.port(port)
       .multithreaded()
       .run();
    
    core::close_pool();
    std::cout << "[app] 数据库连接池已关闭" << std::endl;
    
    return 0;
}