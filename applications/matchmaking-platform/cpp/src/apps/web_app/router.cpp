#include "apps/web_app/router.h"
#include "core/config.h"

#include <filesystem>
#include <fstream>

namespace apps::web_app {

void register_routes(crow::SimpleApp& app) {
    CROW_ROUTE(app, "/")
    ([]() {
        std::filesystem::path path = std::filesystem::path(core::static_dir()) / "public" / "welcome.html";
        std::ifstream file(path);
        if (!file) {
            return crow::response(404, "Not Found");
        }
        std::string content((std::istreambuf_iterator<char>(file)),
                           std::istreambuf_iterator<char>());
        return crow::response(content, "text/html");
    });

    CROW_ROUTE(app, "/welcome")
    ([]() {
        return crow::response(302, "/").add_header("Location", "/");
    });
}

} // namespace apps::web_app