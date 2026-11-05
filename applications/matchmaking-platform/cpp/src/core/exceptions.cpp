#include "core/exceptions.h"

namespace core {

AppException::AppException(int code, const std::string& message, std::optional<nlohmann::json> data)
    : code_(code), message_(message), data_(std::move(data)) {}

int AppException::code() const {
    return code_;
}

const std::string& AppException::message() const {
    return message_;
}

const std::optional<nlohmann::json>& AppException::data() const {
    return data_;
}

nlohmann::json AppException::to_json() const {
    nlohmann::json j;
    j["code"] = code_;
    j["message"] = message_;
    if (data_) {
        j["data"] = *data_;
    }
    return j;
}

const char* AppException::what() const noexcept {
    if (what_.empty()) {
        what_ = message_;
    }
    return what_.c_str();
}

UnauthorizedException::UnauthorizedException(const std::string& message)
    : AppException(401, message) {}

InvalidTokenException::InvalidTokenException(const std::string& message)
    : UnauthorizedException(message) {}

AdminPasswordException::AdminPasswordException(const std::string& message)
    : UnauthorizedException(message) {}

ForbiddenException::ForbiddenException(const std::string& message)
    : AppException(403, message) {}

NotFoundException::NotFoundException(const std::string& resource, const std::string* message)
    : AppException(404, message ? *message : resource + "不存在") {}

AlreadyExistsException::AlreadyExistsException(const std::string& resource, const std::string* message)
    : AppException(409, message ? *message : resource + "已存在") {}

ValidationException::ValidationException(const std::string& message)
    : AppException(422, message) {}

SmsException::SmsException(const std::string& message)
    : AppException(500, message) {}

DatabaseException::DatabaseException(const std::string& message)
    : AppException(500, message) {}

PaymentException::PaymentException(const std::string& message)
    : AppException(500, message) {}

MatchingException::MatchingException(const std::string& message)
    : AppException(500, message) {}

} // namespace core