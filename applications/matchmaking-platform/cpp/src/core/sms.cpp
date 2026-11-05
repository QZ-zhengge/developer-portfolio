#include "core/sms.h"
#include "core/config.h"
#include "core/exceptions.h"

#include <curl/curl.h>
#include <nlohmann/json.hpp>
#include <sstream>

namespace core {

namespace {

size_t write_callback(char* ptr, size_t size, size_t nmemb, std::string* data) {
    data->append(ptr, size * nmemb);
    return size * nmemb;
}

} // namespace

std::map<std::string, std::string> send_verify_code(const std::string& phone, const std::string& code) {
    if (SMS_ACCESS_KEY_ID.empty() || SMS_ACCESS_KEY_SECRET.empty()) {
        throw SmsException("短信服务未配置（缺少 AccessKey）");
    }
    
    try {
        CURL* curl = curl_easy_init();
        if (!curl) {
            throw SmsException("无法初始化 HTTP 客户端");
        }
        
        std::string url = "https://dysmsapi.aliyuncs.com/?"
            "Action=SendSms"
            "&Format=json"
            "&PhoneNumbers=" + phone +
            "&SignName=" + curl_easy_escape(curl, SMS_SIGN_NAME.c_str(), SMS_SIGN_NAME.size()) +
            "&TemplateCode=" + SMS_TEMPLATE_CODE +
            "&TemplateParam=%7B%22code%22%3A%22" + code + "%22%7D"
            "&Version=2017-05-25";
        
        struct curl_slist* headers = nullptr;
        headers = curl_slist_append(headers, "Content-Type: application/json");
        
        curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
        curl_easy_setopt(curl, CURLOPT_SSL_VERIFYPEER, 0L);
        
        std::string response_data;
        curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, write_callback);
        curl_easy_setopt(curl, CURLOPT_WRITEDATA, &response_data);
        
        CURLcode res = curl_easy_perform(curl);
        
        curl_slist_free_all(headers);
        curl_easy_cleanup(curl);
        
        if (res != CURLE_OK) {
            throw SmsException(std::string("HTTP 请求失败: ") + curl_easy_strerror(res));
        }
        
        nlohmann::json resp = nlohmann::json::parse(response_data);
        
        std::map<std::string, std::string> result;
        for (auto& [key, value] : resp.items()) {
            result[key] = value.dump();
        }
        
        if (resp["Code"] != "OK") {
            std::string message = resp["Message"].is_string() ? resp["Message"] : "未知错误";
            throw SmsException("短信发送失败: " + message);
        }
        
        return result;
        
    } catch (const SmsException& e) {
        throw;
    } catch (const std::exception& e) {
        throw SmsException(std::string("短信服务异常: ") + e.what());
    }
}

} // namespace core