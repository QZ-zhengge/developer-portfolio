#include "apps/admin_app/router.h"
#include "apps/admin_app/service.h"
#include "core/config.h"
#include "core/security.h"
#include "core/database.h"

#include <filesystem>
#include <fstream>
#include <nlohmann/json.hpp>
#include "core/uuid_util.h"

namespace apps::admin_app {

namespace {

bool verify_admin(const std::string& token) {
    auto payload = core::decode_token(token);
    return payload && payload->at("role") == "admin";
}

} // namespace

void register_routes(crow::SimpleApp& app) {
    CROW_ROUTE(app, "/admin")
    ([]() {
        std::filesystem::path path = std::filesystem::path(core::admin_app_static_dir()) / "index.html";
        std::ifstream file(path);
        if (!file) {
            return crow::response(404, "Not Found");
        }
        std::string content((std::istreambuf_iterator<char>(file)),
                           std::istreambuf_iterator<char>());
        return crow::response(content, "text/html");
    });

    CROW_ROUTE(app, "/api/admin/login")
    .methods("POST"_method)
    ([](const crow::request& req) {
        auto body = nlohmann::json::parse(req.body);
        std::string username = body["username"];
        std::string password = body["password"];
        
        auto result = service::admin_login(username, password);
        
        if (!result) {
            return crow::response(401, R"({"code":401,"message":"用户名或密码错误"})");
        }
        
        nlohmann::json resp;
        resp["access_token"] = (*result)["access_token"];
        resp["token_type"] = "bearer";
        resp["username"] = (*result)["username"];
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/tables")
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto tables = service::get_all_tables();
        
        nlohmann::json resp;
        resp["tables"] = tables;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/table/<string>")
    ([](const std::string& table, const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto tables = service::get_all_tables();
        bool table_exists = false;
        for (const auto& t : tables) {
            if (t == table) {
                table_exists = true;
                break;
            }
        }
        
        if (!table_exists) {
            return crow::response(404, R"({"code":404,"message":"表不存在"})");
        }
        
        std::optional<int> province_id;
        auto qs = req.url_params;
        if (qs.get("province_id")) {
            province_id = std::stoi(qs.get("province_id"));
        }
        
        auto data = service::get_table_data(table, province_id);
        auto columns = service::get_table_columns(table);
        
        nlohmann::json resp;
        resp["data"] = data;
        resp["columns"] = columns;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/table/<string>")
    .methods("POST"_method)
    ([](const std::string& table, const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto tables = service::get_all_tables();
        bool table_exists = false;
        for (const auto& t : tables) {
            if (t == table) {
                table_exists = true;
                break;
            }
        }
        
        if (!table_exists) {
            return crow::response(404, R"({"code":404,"message":"表不存在"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        auto data = body["data"].get<std::map<std::string, std::string>>();
        
        int new_id = service::insert_record(table, data);
        
        nlohmann::json resp;
        resp["message"] = "新增成功";
        resp["id"] = new_id;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/table/<string>/<int>")
    .methods("PUT"_method)
    ([](const std::string& table, int rid, const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto tables = service::get_all_tables();
        bool table_exists = false;
        for (const auto& t : tables) {
            if (t == table) {
                table_exists = true;
                break;
            }
        }
        
        if (!table_exists) {
            return crow::response(404, R"({"code":404,"message":"表不存在"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        auto data = body["data"].get<std::map<std::string, std::string>>();
        
        int rows = service::update_record(table, rid, data);
        
        if (rows == 0) {
            return crow::response(404, R"({"code":404,"message":"记录不存在或未修改"})");
        }
        
        return crow::response(R"({"message":"更新成功"})");
    });

    CROW_ROUTE(app, "/api/admin/table/<string>/<int>")
    .methods("DELETE"_method)
    ([](const std::string& table, int rid, const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto tables = service::get_all_tables();
        bool table_exists = false;
        for (const auto& t : tables) {
            if (t == table) {
                table_exists = true;
                break;
            }
        }
        
        if (!table_exists) {
            return crow::response(404, R"({"code":404,"message":"表不存在"})");
        }
        
        int rows = service::delete_record(table, rid);
        
        if (rows == 0) {
            return crow::response(404, R"({"code":404,"message":"记录不存在"})");
        }
        
        return crow::response(R"({"message":"删除成功"})");
    });

    CROW_ROUTE(app, "/api/admin/upload/agent_qr/<int>")
    .methods("POST"_method)
    ([](int agent_id, const crow::request& req, const std::vector<crow::multipart::part>& parts) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        for (const auto& part : parts) {
            if (part.name() == "file") {
                std::string content_type = part.content_type();
                if (content_type.substr(0, 6) != "image/") {
                    return crow::response(400, R"({"code":400,"message":"只支持图片文件"})");
                }
                
                std::string filename = part.filename();
                std::string ext = "png";
                size_t dot_pos = filename.rfind('.');
                if (dot_pos != std::string::npos) {
                    ext = filename.substr(dot_pos + 1);
                }
                
                std::string uuid_str = core::generate_uuid();
                
                std::string new_filename = "agent_qr_" + std::to_string(agent_id) + "_" + uuid_str.substr(0, 8) + "." + ext;
                
                std::filesystem::path path = std::filesystem::path(core::uploads_dir()) / new_filename;
                std::filesystem::create_directories(path.parent_path());
                
                std::ofstream file(path, std::ios::binary);
                file << part.body();
                
                service::update_record("agents", agent_id, {{"wechat_qr", "/uploads/" + new_filename}});
                
                nlohmann::json resp;
                resp["message"] = "上传成功";
                resp["url"] = "/uploads/" + new_filename;
                
                return crow::response(resp.dump());
            }
        }
        
        return crow::response(400, R"({"code":400,"message":"缺少文件"})");
    });

    CROW_ROUTE(app, "/api/admin/online_config")
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto cfg = service::get_online_config();
        
        nlohmann::json resp;
        resp["online_min"] = cfg["online_min"];
        resp["online_max"] = cfg["online_max"];
        resp["online_count"] = cfg["online_count"];
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/online_config")
    .methods("PUT"_method)
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        
        if (body.contains("online_min")) {
            service::update_site_config("online_min", std::to_string(body["online_min"]));
        }
        if (body.contains("online_max")) {
            service::update_site_config("online_max", std::to_string(body["online_max"]));
        }
        if (body.contains("online_count")) {
            service::update_site_config("online_count", std::to_string(body["online_count"]));
        }
        
        return crow::response(R"({"message":"配置更新成功"})");
    });

    CROW_ROUTE(app, "/api/admin/admins")
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto admins = service::get_admins();
        
        nlohmann::json resp;
        resp["admins"] = admins;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/admins")
    .methods("POST"_method)
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        auto data = body["data"].get<std::map<std::string, std::string>>();
        
        if (!data.count("password")) {
            return crow::response(400, R"({"code":400,"message":"密码不能为空"})");
        }
        
        int new_id = service::create_admin(data["username"], data["password"]);
        
        nlohmann::json resp;
        resp["message"] = "创建成功";
        resp["id"] = new_id;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/admin/admins/<int>")
    .methods("DELETE"_method)
    ([](int aid, const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        int rows = service::delete_admin(aid);
        
        if (rows == 0) {
            return crow::response(404, R"({"code":404,"message":"管理员不存在"})");
        }
        
        return crow::response(R"({"message":"删除成功"})");
    });

    CROW_ROUTE(app, "/api/admin/agreement")
    .methods("POST"_method)
    ([](const crow::request& req, const std::vector<crow::multipart::part>& parts) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        
        if (!verify_admin(auth_header.substr(7))) {
            return crow::response(403, R"({"code":403,"message":"无效权限"})");
        }
        
        for (const auto& part : parts) {
            if (part.name() == "file") {
                std::string filename = part.filename();
                std::string content;
                
                if (filename.size() >= 4 && filename.substr(filename.size() - 4) == ".txt") {
                    content = part.body();
                } else if (filename.size() >= 5 && 
                          (filename.substr(filename.size() - 5) == ".docx" || 
                           filename.substr(filename.size() - 4) == ".doc")) {
                    content = "[DOCX content extraction not implemented in C++]";
                } else {
                    return crow::response(400, R"({"code":400,"message":"仅支持 .txt / .docx 文件"})");
                }
                
                auto conn = core::get_sync_conn();
                auto row = conn->query_one("SELECT id FROM agreement LIMIT 1");
                
                if (row) {
                    conn->execute(
                        "UPDATE agreement SET content = %s WHERE id = %s",
                        {content, row->at("id")}
                    );
                } else {
                    conn->execute("INSERT INTO agreement (content) VALUES (%s)", {content});
                }
                
                return crow::response(R"({"message":"协议更新成功"})");
            }
        }
        
        return crow::response(400, R"({"code":400,"message":"缺少文件"})");
    });
}

} // namespace apps::admin_app