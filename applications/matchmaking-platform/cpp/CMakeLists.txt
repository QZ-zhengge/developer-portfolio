cmake_minimum_required(VERSION 3.20)
project(integrated_project_cpp VERSION 2.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(BUILD_SHARED_LIBS "Build shared libraries" OFF)

if(MSVC)
    add_compile_options(/W4 /WX)
else()
    add_compile_options(-Wall -Wextra -Wpedantic -Werror)
endif()

find_package(OpenSSL REQUIRED)
find_package(Crow REQUIRED CONFIG)
find_package(unofficial-libmariadb REQUIRED)
find_package(nlohmann_json REQUIRED)

include_directories(${PROJECT_SOURCE_DIR}/include)
include_directories(${PROJECT_SOURCE_DIR}/src)

add_subdirectory(src/core)
add_subdirectory(src/apps)

add_executable(main src/main.cpp)

target_link_libraries(main
    PRIVATE
        core
        apps
        Crow::Crow
        OpenSSL::SSL
        OpenSSL::Crypto
        unofficial::libmariadb
        nlohmann_json::nlohmann_json
)

install(TARGETS main
    RUNTIME DESTINATION bin
)

install(DIRECTORY ${PROJECT_SOURCE_DIR}/frontend
    DESTINATION ${CMAKE_INSTALL_PREFIX}
)

install(DIRECTORY ${PROJECT_SOURCE_DIR}/uploads
    DESTINATION ${CMAKE_INSTALL_PREFIX}
    DIRECTORY_PERMISSIONS OWNER_READ OWNER_WRITE OWNER_EXECUTE
                          GROUP_READ GROUP_EXECUTE
                          WORLD_READ WORLD_EXECUTE
)