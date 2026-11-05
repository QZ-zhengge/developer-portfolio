#include "core/uuid_util.h"

#ifdef _WIN32
#include <windows.h>
#include <rpc.h>
#elif defined(__linux__) || defined(__APPLE__)
#include <uuid/uuid.h>
#else
#include <random>
#endif

namespace core {

std::string generate_uuid() {
#ifdef _WIN32
    UUID uuid;
    UuidCreate(&uuid);
    
    RPC_CSTR str;
    UuidToString(&uuid, &str);
    
    std::string result(reinterpret_cast<const char*>(str));
    
    RpcStringFree(&str);
    
    return result;
#elif defined(__linux__) || defined(__APPLE__)
    uuid_t uuid_obj;
    uuid_generate_random(uuid_obj);
    
    char str[37];
    uuid_unparse(uuid_obj, str);
    
    return std::string(str);
#else
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<> dis(0, 15);
    
    std::string result;
    const char* hex = "0123456789abcdef";
    
    for (int i = 0; i < 36; ++i) {
        if (i == 8 || i == 13 || i == 18 || i == 23) {
            result += '-';
        } else if (i == 14) {
            result += '4';
        } else if (i == 19) {
            result += hex[dis(gen) & 0x3 | 0x8];
        } else {
            result += hex[dis(gen)];
        }
    }
    
    return result;
#endif
}

} // namespace core