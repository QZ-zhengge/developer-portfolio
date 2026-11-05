add_library(core
    config.cpp
    database.cpp
    security.cpp
    exceptions.cpp
    sms.cpp
    uuid_util.cpp
)

target_link_libraries(core
    PUBLIC
        Crow::Crow
        OpenSSL::SSL
        OpenSSL::Crypto
        unofficial::libmariadb
        nlohmann_json::nlohmann_json
)

target_include_directories(core
    PUBLIC
        ${PROJECT_SOURCE_DIR}/include
        ${PROJECT_SOURCE_DIR}/src
)