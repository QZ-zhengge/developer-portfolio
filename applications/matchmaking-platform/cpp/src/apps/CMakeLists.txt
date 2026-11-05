add_library(apps
    web_app/router.cpp
    user_app/router.cpp
    user_app/service.cpp
    admin_app/router.cpp
    admin_app/service.cpp
)

target_link_libraries(apps
    PUBLIC
        core
        Crow::Crow
        mariadb-connector-c
        nlohmann_json::nlohmann_json
)

target_include_directories(apps
    PUBLIC
        ${PROJECT_SOURCE_DIR}/include
        ${PROJECT_SOURCE_DIR}/src
)