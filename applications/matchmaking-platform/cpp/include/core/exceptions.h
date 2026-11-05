#pragma once

#include <exception>
#include <string>
#include <optional>
#include <nlohmann/json.hpp>

namespace core {

class AppException : public std::exception {
public:
    AppException(int code, const std::string& message, std::optional<nlohmann::json> data = std::nullopt);
    
    int code() const;
    const std::string& message() const;
    const std::optional<nlohmann::json>& data() const;
    
    nlohmann::json to_json() const;
    
    const char* what() const noexcept override;

private:
    int code_;
    std::string message_;
    std::optional<nlohmann::json> data_;
    mutable std::string what_;
};

class UnauthorizedException : public AppException {
public:
    explicit UnauthorizedException(const std::string& message = "未授权，请先登录");
};

class InvalidTokenException : public UnauthorizedException {
public:
    explicit InvalidTokenException(const std::string& message = "认证令牌无效");
};

class AdminPasswordException : public UnauthorizedException {
public:
    explicit AdminPasswordException(const std::string& message = "用户名或密码错误");
};

class ForbiddenException : public AppException {
public:
    explicit ForbiddenException(const std::string& message = "权限不足");
};

class NotFoundException : public AppException {
public:
    explicit NotFoundException(const std::string& resource = "资源", const std::string* message = nullptr);
};

class AlreadyExistsException : public AppException {
public:
    explicit AlreadyExistsException(const std::string& resource = "资源", const std::string* message = nullptr);
};

class ValidationException : public AppException {
public:
    explicit ValidationException(const std::string& message = "数据校验失败");
};

class SmsException : public AppException {
public:
    explicit SmsException(const std::string& message = "短信服务异常");
};

class DatabaseException : public AppException {
public:
    explicit DatabaseException(const std::string& message = "数据库操作异常");
};

class PaymentException : public AppException {
public:
    explicit PaymentException(const std::string& message = "支付处理异常");
};

class MatchingException : public AppException {
public:
    explicit MatchingException(const std::string& message = "匹配服务异常");
};

} // namespace core