#pragma once

#include <memory>
#include <vector>
#include <map>
#include <string>
#include <optional>

struct st_mysql;
struct st_mysql_res;

namespace core {

class DatabasePool;
class DatabaseConnection;

class DatabasePool {
public:
    static DatabasePool& instance();
    
    std::shared_ptr<DatabaseConnection> acquire();
    void init();
    void close();
    
private:
    DatabasePool();
    ~DatabasePool();
    
    DatabasePool(const DatabasePool&) = delete;
    DatabasePool& operator=(const DatabasePool&) = delete;
    
    class Impl;
    std::unique_ptr<Impl> impl_;
};

class DatabaseConnection {
public:
    ~DatabaseConnection();
    
    bool execute(const std::string& sql);
    bool execute(const std::string& sql, const std::vector<std::string>& params);
    
    std::vector<std::map<std::string, std::string>> query(const std::string& sql);
    std::vector<std::map<std::string, std::string>> query(const std::string& sql, const std::vector<std::string>& params);
    
    std::optional<std::map<std::string, std::string>> query_one(const std::string& sql);
    std::optional<std::map<std::string, std::string>> query_one(const std::string& sql, const std::vector<std::string>& params);
    
    unsigned long long last_insert_id();
    int affected_rows();
    
private:
    friend class DatabasePool;
    explicit DatabaseConnection(st_mysql* conn);
    
    st_mysql* conn_;
};

void init_pool();
std::shared_ptr<DatabaseConnection> get_pool();
void close_pool();
std::unique_ptr<DatabaseConnection> get_sync_conn();

} // namespace core