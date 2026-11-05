#include "core/security.h"
#include "core/config.h"

#include <openssl/hmac.h>
#include <openssl/evp.h>
#include <openssl/rand.h>
#include <openssl/buffer.h>
#include <jwt-cpp/jwt.h>
#include <sstream>
#include <iomanip>
#include <ctime>

namespace core {

namespace {

std::string base64_encode(const unsigned char* data, size_t len) {
    BIO* b64 = BIO_new(BIO_f_base64());
    BIO_set_flags(b64, BIO_FLAGS_BASE64_NO_NL);
    BIO* bmem = BIO_new(BIO_s_mem());
    b64 = BIO_push(b64, bmem);
    
    BIO_write(b64, data, len);
    BIO_flush(b64);
    
    char* buf;
    size_t size = BIO_get_mem_data(b64, &buf);
    std::string result(buf, size);
    
    BIO_free_all(b64);
    return result;
}

std::string base64_decode(const std::string& encoded) {
    BIO* b64 = BIO_new(BIO_f_base64());
    BIO_set_flags(b64, BIO_FLAGS_BASE64_NO_NL);
    BIO* bmem = BIO_new_mem_buf(encoded.data(), encoded.size());
    bmem = BIO_push(b64, bmem);
    
    std::vector<char> buffer(encoded.size());
    int len = BIO_read(bmem, buffer.data(), buffer.size());
    
    BIO_free_all(bmem);
    
    return std::string(buffer.data(), len);
}

std::string hex_encode(const unsigned char* data, size_t len) {
    std::stringstream ss;
    ss << std::hex << std::setfill('0');
    for (size_t i = 0; i < len; ++i) {
        ss << std::setw(2) << static_cast<int>(data[i]);
    }
    return ss.str();
}

bool pbkdf2_sha256_verify(const std::string& password, const std::string& hash) {
    if (hash.empty() || hash.substr(0, 14) != "$pbkdf2-sha256$") {
        return false;
    }
    
    size_t dollar1 = 14;
    size_t dollar2 = hash.find('$', dollar1);
    size_t dollar3 = hash.find('$', dollar2 + 1);
    
    if (dollar2 == std::string::npos || dollar3 == std::string::npos) {
        return false;
    }
    
    int iterations = std::stoi(hash.substr(dollar1, dollar2 - dollar1));
    std::string salt = base64_decode(hash.substr(dollar2 + 1, dollar3 - dollar2 - 1));
    std::string expected_hash = hash.substr(dollar3 + 1);
    
    unsigned char derived[32];
    PKCS5_PBKDF2_HMAC(password.c_str(), password.size(),
                      reinterpret_cast<const unsigned char*>(salt.data()), salt.size(),
                      iterations, EVP_sha256(), sizeof(derived), derived);
    
    std::string actual_hash = base64_encode(derived, sizeof(derived));
    return actual_hash == expected_hash;
}

std::string pbkdf2_sha256_hash(const std::string& password) {
    unsigned char salt[16];
    RAND_bytes(salt, sizeof(salt));
    
    const int iterations = 29000;
    unsigned char derived[32];
    PKCS5_PBKDF2_HMAC(password.c_str(), password.size(),
                      salt, sizeof(salt), iterations, EVP_sha256(),
                      sizeof(derived), derived);
    
    std::stringstream ss;
    ss << "$pbkdf2-sha256$" << iterations << "$"
       << base64_encode(salt, sizeof(salt)) << "$"
       << base64_encode(derived, sizeof(derived));
    
    return ss.str();
}

} // namespace

std::string hash_password(const std::string& raw) {
    return pbkdf2_sha256_hash(raw);
}

bool verify_password(const std::string& raw, const std::string& hashed) {
    return pbkdf2_sha256_verify(raw, hashed);
}

std::string create_user_token(int user_id, const std::string& username) {
    auto now = std::chrono::system_clock::now();
    auto expires = now + std::chrono::minutes(USER_TOKEN_EXPIRE_MINUTES);
    
    auto token = jwt::create()
        .set_issuer("动融配对平台")
        .set_type("JWT")
        .set_payload_claim("sub", jwt::claim(std::to_string(user_id)))
        .set_payload_claim("username", jwt::claim(username))
        .set_payload_claim("role", jwt::claim("user"))
        .set_expires_at(expires)
        .sign(jwt::algorithm::hs256(SECRET_KEY));
    
    return token;
}

std::string create_admin_token() {
    auto now = std::chrono::system_clock::now();
    auto expires = now + std::chrono::hours(ADMIN_TOKEN_EXPIRE_HOURS);
    
    auto token = jwt::create()
        .set_issuer("动融配对平台")
        .set_type("JWT")
        .set_payload_claim("role", jwt::claim("admin"))
        .set_expires_at(expires)
        .sign(jwt::algorithm::hs256(SECRET_KEY));
    
    return token;
}

std::optional<std::map<std::string, std::string>> decode_token(const std::string& token) {
    try {
        auto decoded = jwt::decode(token);
        
        std::map<std::string, std::string> payload;
        for (const auto& claim : decoded.get_payload_claims()) {
            payload[claim.first] = claim.second.to_string();
        }
        
        auto verifier = jwt::verify()
            .allow_algorithm(jwt::algorithm::hs256(SECRET_KEY));
        
        verifier.verify(decoded);
        
        return payload;
    } catch (...) {
        return std::nullopt;
    }
}

bool verify_admin_token(const std::string& token) {
    auto payload = decode_token(token);
    return payload && payload->at("role") == "admin";
}

bool verify_user_token(const std::string& token) {
    auto payload = decode_token(token);
    return payload && payload->at("role") == "user";
}

std::optional<std::map<std::string, std::string>> get_current_user(const std::string& token) {
    auto payload = decode_token(token);
    if (!payload || (*payload)["role"] != "user") {
        return std::nullopt;
    }
    return payload;
}

} // namespace core