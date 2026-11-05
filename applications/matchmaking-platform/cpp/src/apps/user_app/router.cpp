#include "apps/user_app/router.h"
#include "apps/user_app/service.h"
#include "core/config.h"
#include "core/security.h"
#include "core/sms.h"
#include "core/database.h"
#include "core/exceptions.h"

#include <filesystem>
#include <fstream>
#include <random>
#include <nlohmann/json.hpp>

namespace apps::user_app {

namespace {

std::optional<std::map<std::string, std::string>> get_auth_user(const std::string& token) {
    auto payload = core::decode_token(token);
    if (!payload || (*payload)["role"] != "user") {
        return std::nullopt;
    }
    int user_id = std::stoi((*payload)["sub"]);
    return service::get_user_by_id(user_id);
}

} // namespace

void register_routes(crow::SimpleApp& app) {
    CROW_ROUTE(app, "/user")
    ([]() {
        std::filesystem::path path = std::filesystem::path(core::user_app_static_dir()) / "index.html";
        std::ifstream file(path);
        if (!file) {
            return crow::response(404, "Not Found");
        }
        std::string content((std::istreambuf_iterator<char>(file)),
                           std::istreambuf_iterator<char>());
        return crow::response(content, "text/html");
    });

    CROW_ROUTE(app, "/agreement")
    ([]() {
        std::filesystem::path path = std::filesystem::path(core::static_dir()) / "public" / "agreement.html";
        std::ifstream file(path);
        if (!file) {
            return crow::response(404, "Not Found");
        }
        std::string content((std::istreambuf_iterator<char>(file)),
                           std::istreambuf_iterator<char>());
        return crow::response(content, "text/html");
    });

    CROW_ROUTE(app, "/api/send_code")
    .methods("POST"_method)
    ([](const crow::request& req) {
        auto body = nlohmann::json::parse(req.body);
        std::string phone = body["phone"];
        
        if (phone.size() != 11) {
            return crow::response(400, R"({"code":400,"message":"请输入正确的11位手机号"})");
        }
        
        std::random_device rd;
        std::mt19937 gen(rd());
        std::uniform_int_distribution<> dis(100000, 999999);
        std::string code = std::to_string(dis(gen));
        
        try {
            core::send_verify_code(phone, code);
        } catch (const core::SmsException& e) {
            return crow::response(500, R"({"code":500,"message":")" + e.message() + R"("})");
        }
        
        service::create_verify_code(phone, code);
        
        return crow::response(R"({"message":"验证码已发送"})");
    });

    CROW_ROUTE(app, "/api/login")
    .methods("POST"_method)
    ([](const crow::request& req) {
        auto body = nlohmann::json::parse(req.body);
        std::string phone = body["phone"];
        std::string code = body["code"];
        
        if (!service::consume_verify_code(phone, code)) {
            return crow::response(400, R"({"code":400,"message":"验证码错误或已过期"})");
        }
        
        auto user = service::get_user_by_phone(phone);
        bool is_new = !user;
        
        if (is_new) {
            std::string username = "用户" + phone.substr(phone.size() - 4);
            int user_id = service::create_user(username, phone);
            user = service::get_user_by_id(user_id);
            service::record_login(user_id, true);
        } else {
            service::record_login(std::stoi(user->at("id")), false);
        }
        
        std::string token = core::create_user_token(
            std::stoi(user->at("id")),
            user->at("username")
        );
        
        nlohmann::json resp;
        resp["access_token"] = token;
        resp["token_type"] = "bearer";
        resp["username"] = user->at("username");
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/provinces")
    ([]() {
        auto provinces = service::get_all_provinces();
        nlohmann::json resp;
        resp["provinces"] = provinces;
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/cities/<int>")
    ([](int province_id) {
        auto cities = service::get_cities_by_province(province_id);
        nlohmann::json resp;
        resp["cities"] = cities;
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/available_cities")
    ([]() {
        auto cities = service::get_available_cities();
        nlohmann::json resp;
        resp["cities"] = cities;
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/order")
    .methods("POST"_method)
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        std::string token = auth_header.substr(7);
        
        auto user = get_auth_user(token);
        if (!user) {
            return crow::response(401, R"({"code":401,"message":"无效的认证令牌"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        int province_id = body["province_id"];
        
        auto provinces = service::get_all_provinces();
        std::optional<std::map<std::string, std::string>> province;
        for (const auto& p : provinces) {
            if (std::stoi(p.at("id")) == province_id) {
                province = p;
                break;
            }
        }
        
        if (!province) {
            return crow::response(400, R"({"code":400,"message":"无效的省份"})");
        }
        
        std::string region = province->at("name");
        auto cities = service::get_cities_by_province(province_id);
        std::optional<int> city_id;
        if (!cities.empty()) {
            city_id = std::stoi(cities[0].at("id"));
        }
        
        int order_id = service::create_order(
            std::stoi(user->at("id")),
            region,
            city_id
        );
        
        nlohmann::json resp;
        resp["order_id"] = order_id;
        resp["message"] = "订单创建成功";
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/match/step")
    .methods("POST"_method)
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        std::string token = auth_header.substr(7);
        
        auto user = get_auth_user(token);
        if (!user) {
            return crow::response(401, R"({"code":401,"message":"无效的认证令牌"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        int step = body["step"];
        
        if (step == 1 || step == 2) {
            auto fake_agents = service::get_random_fake_agents(step);
            std::string name = "小王";
            std::string avatar = "😃";
            
            if (!fake_agents.empty()) {
                size_t idx = std::min(static_cast<size_t>(step - 1), fake_agents.size() - 1);
                name = fake_agents[idx].at("name");
                if (fake_agents[idx].count("avatar")) {
                    avatar = fake_agents[idx].at("avatar");
                }
            }
            
            nlohmann::json resp;
            resp["matched"] = true;
            resp["name"] = name;
            resp["avatar"] = avatar;
            resp["status"] = "busy";
            resp["real"] = false;
            
            return crow::response(resp.dump());
        }
        
        if (step == 3) {
            auto conn = core::get_pool();
            auto order = conn->query_one(R"(
                SELECT id, city_id, region FROM orders
                WHERE user_id = %s AND status = 'pending' ORDER BY id DESC LIMIT 1
            )", {user->at("id")});
            
            if (!order) {
                return crow::response(400, R"({"code":400,"message":"未找到有效订单，请重新下单"})");
            }
            
            auto agent = service::get_agent_by_city(std::stoi(order->at("city_id")));
            
            if (!agent) {
                nlohmann::json resp;
                resp["matched"] = false;
                resp["message"] = "当前地区「" + order->at("region") + "」暂无客服服务，请稍后再试或选择其他地区";
                return crow::response(resp.dump());
            }
            
            nlohmann::json resp;
            resp["matched"] = true;
            resp["name"] = agent->at("name");
            resp["avatar"] = "👨‍💼";
            resp["status"] = "online";
            resp["real"] = true;
            resp["agent_id"] = agent->at("id");
            resp["order_id"] = order->at("id");
            
            return crow::response(resp.dump());
        }
        
        return crow::response(400, R"({"code":400,"message":"无效的匹配步骤"})");
    });

    CROW_ROUTE(app, "/api/agent/qr/<int>")
    ([](int agent_id, const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        std::string token = auth_header.substr(7);
        
        if (!get_auth_user(token)) {
            return crow::response(401, R"({"code":401,"message":"无效的认证令牌"})");
        }
        
        auto conn = core::get_pool();
        auto agent = conn->query_one(
            "SELECT wechat_qr, wechat_id FROM agents WHERE id = %s AND status = 'active'",
            {std::to_string(agent_id)}
        );
        
        if (!agent) {
            return crow::response(404, R"({"code":404,"message":"客服不存在"})");
        }
        
        nlohmann::json resp;
        resp["wechat_qr"] = agent->count("wechat_qr") ? agent->at("wechat_qr") : "";
        resp["wechat_id"] = agent->count("wechat_id") ? agent->at("wechat_id") : "";
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/user/orders")
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        std::string token = auth_header.substr(7);
        
        auto user = get_auth_user(token);
        if (!user) {
            return crow::response(401, R"({"code":401,"message":"无效的认证令牌"})");
        }
        
        auto orders = service::get_user_orders(std::stoi(user->at("id")));
        
        nlohmann::json resp;
        resp["orders"] = orders;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/payment/confirm")
    .methods("POST"_method)
    ([](const crow::request& req) {
        std::string auth_header = req.get_header_value("Authorization");
        if (auth_header.empty() || auth_header.substr(0, 7) != "Bearer ") {
            return crow::response(401, R"({"code":401,"message":"未授权"})");
        }
        std::string token = auth_header.substr(7);
        
        auto user = get_auth_user(token);
        if (!user) {
            return crow::response(401, R"({"code":401,"message":"无效的认证令牌"})");
        }
        
        auto body = nlohmann::json::parse(req.body);
        int order_id = body["order_id"];
        
        auto order = service::get_order_by_id(order_id);
        
        if (!order || std::stoi(order->at("user_id")) != std::stoi(user->at("id"))) {
            return crow::response(404, R"({"code":404,"message":"订单不存在"})");
        }
        
        std::string status = order->at("status");
        if (status == "paid" || status == "matched") {
            nlohmann::json resp;
            resp["message"] = "订单已完成";
            resp["status"] = status;
            return crow::response(resp.dump());
        }
        
        service::update_order_paid(order_id);
        
        nlohmann::json resp;
        resp["message"] = "支付成功";
        resp["status"] = "paid";
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/online_count")
    ([]() {
        auto config = service::get_online_config();
        
        std::random_device rd;
        std::mt19937 gen(rd());
        std::uniform_int_distribution<> dis(-50, 50);
        int delta = dis(gen);
        int new_count = std::max(config["min"], std::min(config["max"], config["count"] + delta));
        
        service::update_site_config("online_count", std::to_string(new_count));
        
        nlohmann::json resp;
        resp["online_count"] = new_count;
        
        return crow::response(resp.dump());
    });

    CROW_ROUTE(app, "/api/agreement")
    ([]() {
        auto result = service::get_agreement();
        
        nlohmann::json resp;
        resp["content"] = result["content"];
        resp["updated_at"] = result["updated_at"];
        
        return crow::response(resp.dump());
    });
}

} // namespace apps::user_app