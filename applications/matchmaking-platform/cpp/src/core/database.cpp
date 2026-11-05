#include "core/database.h"
#include "core/config.h"
#include "core/exceptions.h"

#include <mysql.h>
#include <mutex>
#include <queue>
#include <stdexcept>

namespace core {

namespace {

const std::vector<std::string> DDL = {
    R"(CREATE TABLE IF NOT EXISTS provinces (
        id   INT         NOT NULL,
        name VARCHAR(50) NOT NULL,
        PRIMARY KEY (id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS cities (
        id          INT         NOT NULL,
        province_id INT         NOT NULL,
        name        VARCHAR(50) NOT NULL,
        PRIMARY KEY (id),
        KEY idx_province_id (province_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS users (
        id            INT          AUTO_INCREMENT PRIMARY KEY,
        username      VARCHAR(50)  NOT NULL,
        phone         VARCHAR(20)  DEFAULT NULL,
        password_hash VARCHAR(255) NOT NULL,
        openid        VARCHAR(100) DEFAULT NULL,
        unionid       VARCHAR(100) DEFAULT NULL,
        nickname      VARCHAR(100) DEFAULT NULL,
        avatar        VARCHAR(500) DEFAULT NULL,
        wechat_phone  VARCHAR(20)  DEFAULT NULL,
        created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY uq_phone  (phone),
        UNIQUE KEY uq_openid (openid)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS verify_codes (
        id         INT         AUTO_INCREMENT PRIMARY KEY,
        phone      VARCHAR(20) NOT NULL,
        code       VARCHAR(10) NOT NULL,
        used       TINYINT(1)  DEFAULT 0,
        created_at TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
        KEY idx_phone (phone)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS orders (
        id           INT         AUTO_INCREMENT PRIMARY KEY,
        user_id      INT         NOT NULL,
        region       VARCHAR(50) DEFAULT NULL,
        city_id      INT         DEFAULT NULL,
        status       VARCHAR(20) DEFAULT 'pending',
        out_trade_no VARCHAR(64) DEFAULT NULL,
        paid_at      DATETIME    DEFAULT NULL,
        created_at   TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
        KEY idx_user_id (user_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS agents (
        id         INT          AUTO_INCREMENT PRIMARY KEY,
        name       VARCHAR(50)  NOT NULL,
        city_id    INT          DEFAULT NULL,
        region     VARCHAR(100) DEFAULT NULL,
        wechat_qr  VARCHAR(500) DEFAULT NULL,
        wechat_id  VARCHAR(100) DEFAULT NULL,
        status     VARCHAR(20)  DEFAULT 'active',
        created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
        KEY idx_city_id (city_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS fake_agents (
        id         INT          AUTO_INCREMENT PRIMARY KEY,
        name       VARCHAR(50)  NOT NULL,
        avatar     VARCHAR(500) DEFAULT NULL,
        tag        VARCHAR(100) DEFAULT NULL,
        created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS admins (
        id            INT          AUTO_INCREMENT PRIMARY KEY,
        username      VARCHAR(50)  NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS site_config (
        id           INT          AUTO_INCREMENT PRIMARY KEY,
        config_key   VARCHAR(100) NOT NULL UNIQUE,
        config_value VARCHAR(500) DEFAULT NULL,
        updated_at   TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS user_login_stats (
        id                  INT        AUTO_INCREMENT PRIMARY KEY,
        user_id             INT        NOT NULL,
        first_register_time DATETIME   DEFAULT NULL,
        login_time          DATETIME   DEFAULT CURRENT_TIMESTAMP,
        purchased_service   TINYINT(1) DEFAULT 0,
        payment_success     TINYINT(1) DEFAULT 0,
        KEY idx_user_id (user_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
    
    R"(CREATE TABLE IF NOT EXISTS agreement (
        id         INT       AUTO_INCREMENT PRIMARY KEY,
        title      VARCHAR(200) DEFAULT NULL,
        content    LONGTEXT     DEFAULT NULL,
        updated_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)",
};

const std::vector<std::string> SEED_SQL = {
    R"(INSERT INTO provinces (id, name) VALUES
       (1,'北京'),(2,'天津'),(3,'河北'),(4,'山西'),(5,'内蒙古'),
       (6,'辽宁'),(7,'吉林'),(8,'黑龙江'),(9,'上海'),(10,'江苏'),
       (11,'浙江'),(12,'安徽'),(13,'福建'),(14,'江西'),(15,'山东'),
       (16,'河南'),(17,'湖北'),(18,'湖南'),(19,'广东'),(20,'广西'),
       (21,'海南'),(22,'重庆'),(23,'四川'),(24,'贵州'),(25,'云南'),
       (26,'西藏'),(27,'陕西'),(28,'甘肃'),(29,'青海'),(30,'宁夏'),
       (31,'新疆'),(32,'台湾')
       ON DUPLICATE KEY UPDATE name=VALUES(name))",
    
    R"(INSERT INTO cities (id, province_id, name) VALUES
       (1,1,'东城区'),(2,1,'西城区'),(3,1,'朝阳区'),(4,1,'丰台区'),
       (5,1,'石景山区'),(6,1,'海淀区'),(7,1,'通州区'),
       (100,19,'广州'),(101,19,'深圳'),(102,19,'珠海'),
       (103,19,'东莞'),(104,19,'佛山'),(105,19,'中山')
       ON DUPLICATE KEY UPDATE name=VALUES(name))",
    
    R"(INSERT INTO site_config (config_key, config_value) VALUES
       ('online_min','1000'),('online_max','5000'),('online_count','3000')
       ON DUPLICATE KEY UPDATE config_value=VALUES(config_value))",
};

void _create_database_if_not_exists() {
    MYSQL* conn = mysql_init(nullptr);
    if (!conn) {
        throw DatabaseException("无法初始化 MySQL 连接");
    }
    
    if (!mysql_real_connect(conn, MYSQL_HOST.c_str(), MYSQL_USER.c_str(), 
                           MYSQL_PASSWORD.c_str(), nullptr, MYSQL_PORT, nullptr, 0)) {
        mysql_close(conn);
        throw DatabaseException(std::string("连接数据库失败: ") + mysql_error(conn));
    }
    
    std::string sql = "CREATE DATABASE IF NOT EXISTS `" + MYSQL_DB + 
                      "` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci";
    if (mysql_query(conn, sql.c_str())) {
        mysql_close(conn);
        throw DatabaseException(std::string("创建数据库失败: ") + mysql_error(conn));
    }
    
    mysql_close(conn);
}

void _init_schema_sync() {
    _create_database_if_not_exists();
    
    MYSQL* conn = mysql_init(nullptr);
    if (!conn) {
        throw DatabaseException("无法初始化 MySQL 连接");
    }
    
    if (!mysql_real_connect(conn, MYSQL_HOST.c_str(), MYSQL_USER.c_str(),
                           MYSQL_PASSWORD.c_str(), MYSQL_DB.c_str(), MYSQL_PORT, nullptr, 0)) {
        mysql_close(conn);
        throw DatabaseException(std::string("连接数据库失败: ") + mysql_error(conn));
    }
    
    if (mysql_set_character_set(conn, "utf8mb4")) {
        mysql_close(conn);
        throw DatabaseException(std::string("设置字符集失败: ") + mysql_error(conn));
    }
    
    for (const auto& ddl : DDL) {
        if (mysql_query(conn, ddl.c_str())) {
            mysql_close(conn);
            throw DatabaseException(std::string("执行 DDL 失败: ") + mysql_error(conn));
        }
    }
    
    for (const auto& sql : SEED_SQL) {
        if (mysql_query(conn, sql.c_str())) {
            mysql_close(conn);
            throw DatabaseException(std::string("执行种子 SQL 失败: ") + mysql_error(conn));
        }
    }
    
    mysql_close(conn);
}

} // namespace

class DatabasePool::Impl {
public:
    ~Impl() {
        while (!pool_.empty()) {
            auto conn = pool_.front();
            pool_.pop();
            mysql_close(conn);
        }
    }
    
    void init() {
        _init_schema_sync();
        for (int i = 0; i < 10; ++i) {
            MYSQL* conn = mysql_init(nullptr);
            if (!conn) continue;
            
            if (mysql_real_connect(conn, MYSQL_HOST.c_str(), MYSQL_USER.c_str(),
                                  MYSQL_PASSWORD.c_str(), MYSQL_DB.c_str(), 
                                  MYSQL_PORT, nullptr, 0)) {
                mysql_set_character_set(conn, "utf8mb4");
                pool_.push(conn);
            } else {
                mysql_close(conn);
            }
        }
    }
    
    MYSQL* acquire() {
        std::lock_guard<std::mutex> lock(mutex_);
        if (pool_.empty()) {
            MYSQL* conn = mysql_init(nullptr);
            if (conn && mysql_real_connect(conn, MYSQL_HOST.c_str(), MYSQL_USER.c_str(),
                                          MYSQL_PASSWORD.c_str(), MYSQL_DB.c_str(),
                                          MYSQL_PORT, nullptr, 0)) {
                mysql_set_character_set(conn, "utf8mb4");
                return conn;
            }
            if (conn) mysql_close(conn);
            return nullptr;
        }
        
        MYSQL* conn = pool_.front();
        pool_.pop();
        
        if (mysql_ping(conn) != 0) {
            mysql_close(conn);
            conn = mysql_init(nullptr);
            if (conn && mysql_real_connect(conn, MYSQL_HOST.c_str(), MYSQL_USER.c_str(),
                                          MYSQL_PASSWORD.c_str(), MYSQL_DB.c_str(),
                                          MYSQL_PORT, nullptr, 0)) {
                mysql_set_character_set(conn, "utf8mb4");
            } else {
                if (conn) mysql_close(conn);
                return nullptr;
            }
        }
        
        return conn;
    }
    
    void release(MYSQL* conn) {
        std::lock_guard<std::mutex> lock(mutex_);
        if (pool_.size() < 20) {
            pool_.push(conn);
        } else {
            mysql_close(conn);
        }
    }
    
private:
    std::queue<MYSQL*> pool_;
    std::mutex mutex_;
};

DatabasePool::DatabasePool() : impl_(std::make_unique<Impl>()) {}

DatabasePool::~DatabasePool() = default;

DatabasePool& DatabasePool::instance() {
    static DatabasePool pool;
    return pool;
}

std::shared_ptr<DatabaseConnection> DatabasePool::acquire() {
    MYSQL* conn = impl_->acquire();
    if (!conn) {
        throw DatabaseException("无法获取数据库连接");
    }
    return std::shared_ptr<DatabaseConnection>(new DatabaseConnection(conn),
        [this](DatabaseConnection* p) {
            impl_->release(p->conn_);
            delete p;
        });
}

void DatabasePool::init() {
    impl_->init();
}

void DatabasePool::close() {
    // Impl 的析构函数会清理所有连接
}

DatabaseConnection::DatabaseConnection(st_mysql* conn) : conn_(conn) {}

DatabaseConnection::~DatabaseConnection() {
    // 由 pool 管理连接的生命周期
}

bool DatabaseConnection::execute(const std::string& sql) {
    return mysql_query(conn_, sql.c_str()) == 0;
}

bool DatabaseConnection::execute(const std::string& sql, const std::vector<std::string>& params) {
    MYSQL_STMT* stmt = mysql_stmt_init(conn_);
    if (!stmt) return false;
    
    if (mysql_stmt_prepare(stmt, sql.c_str(), sql.size())) {
        mysql_stmt_close(stmt);
        return false;
    }
    
    std::vector<MYSQL_BIND> binds(params.size());
    std::vector<unsigned long> lengths(params.size());
    std::vector<const char*> data(params.size());
    
    for (size_t i = 0; i < params.size(); ++i) {
        data[i] = params[i].c_str();
        lengths[i] = params[i].size();
        binds[i].buffer_type = MYSQL_TYPE_STRING;
        binds[i].buffer = const_cast<char*>(data[i]);
        binds[i].buffer_length = params[i].size();
        binds[i].length = &lengths[i];
    }
    
    if (mysql_stmt_bind_param(stmt, binds.data())) {
        mysql_stmt_close(stmt);
        return false;
    }
    
    bool result = mysql_stmt_execute(stmt) == 0;
    mysql_stmt_close(stmt);
    return result;
}

std::vector<std::map<std::string, std::string>> DatabaseConnection::query(const std::string& sql) {
    std::vector<std::map<std::string, std::string>> result;
    
    if (mysql_query(conn_, sql.c_str())) {
        return result;
    }
    
    MYSQL_RES* res = mysql_store_result(conn_);
    if (!res) {
        return result;
    }
    
    int num_cols = mysql_num_fields(res);
    MYSQL_FIELD* fields = mysql_fetch_fields(res);
    
    MYSQL_ROW row;
    while ((row = mysql_fetch_row(res)) != nullptr) {
        std::map<std::string, std::string> row_map;
        unsigned long* lengths = mysql_fetch_lengths(res);
        for (int i = 0; i < num_cols; ++i) {
            if (row[i]) {
                row_map[fields[i].name] = std::string(row[i], lengths[i]);
            } else {
                row_map[fields[i].name] = "";
            }
        }
        result.push_back(row_map);
    }
    
    mysql_free_result(res);
    return result;
}

std::vector<std::map<std::string, std::string>> DatabaseConnection::query(const std::string& sql, const std::vector<std::string>& params) {
    std::vector<std::map<std::string, std::string>> result;
    
    MYSQL_STMT* stmt = mysql_stmt_init(conn_);
    if (!stmt) return result;
    
    if (mysql_stmt_prepare(stmt, sql.c_str(), sql.size())) {
        mysql_stmt_close(stmt);
        return result;
    }
    
    std::vector<MYSQL_BIND> binds(params.size());
    std::vector<unsigned long> lengths(params.size());
    std::vector<const char*> data(params.size());
    
    for (size_t i = 0; i < params.size(); ++i) {
        data[i] = params[i].c_str();
        lengths[i] = params[i].size();
        binds[i].buffer_type = MYSQL_TYPE_STRING;
        binds[i].buffer = const_cast<char*>(data[i]);
        binds[i].buffer_length = params[i].size();
        binds[i].length = &lengths[i];
    }
    
    if (mysql_stmt_bind_param(stmt, binds.data())) {
        mysql_stmt_close(stmt);
        return result;
    }
    
    if (mysql_stmt_execute(stmt)) {
        mysql_stmt_close(stmt);
        return result;
    }
    
    MYSQL_RES* res = mysql_stmt_result_metadata(stmt);
    if (!res) {
        mysql_stmt_close(stmt);
        return result;
    }
    
    int num_cols = mysql_num_fields(res);
    MYSQL_FIELD* fields = mysql_fetch_fields(res);
    
    std::vector<MYSQL_BIND> result_binds(num_cols);
    std::vector<char*> buffers(num_cols);
    std::vector<unsigned long> buffer_lengths(num_cols);
    std::vector<my_bool> is_null(num_cols);
    
    for (int i = 0; i < num_cols; ++i) {
        buffers[i] = new char[fields[i].max_length + 1];
        buffer_lengths[i] = fields[i].max_length;
        result_binds[i].buffer_type = fields[i].type;
        result_binds[i].buffer = buffers[i];
        result_binds[i].buffer_length = fields[i].max_length + 1;
        result_binds[i].length = &buffer_lengths[i];
        result_binds[i].is_null = &is_null[i];
    }
    
    mysql_stmt_bind_result(stmt, result_binds.data());
    
    while (mysql_stmt_fetch(stmt) == 0) {
        std::map<std::string, std::string> row_map;
        for (int i = 0; i < num_cols; ++i) {
            if (!is_null[i]) {
                row_map[fields[i].name] = std::string(buffers[i], buffer_lengths[i]);
            } else {
                row_map[fields[i].name] = "";
            }
        }
        result.push_back(row_map);
    }
    
    for (auto& buf : buffers) {
        delete[] buf;
    }
    
    mysql_free_result(res);
    mysql_stmt_close(stmt);
    
    return result;
}

std::optional<std::map<std::string, std::string>> DatabaseConnection::query_one(const std::string& sql) {
    auto result = query(sql);
    if (result.empty()) {
        return std::nullopt;
    }
    return result[0];
}

std::optional<std::map<std::string, std::string>> DatabaseConnection::query_one(const std::string& sql, const std::vector<std::string>& params) {
    auto result = query(sql, params);
    if (result.empty()) {
        return std::nullopt;
    }
    return result[0];
}

unsigned long long DatabaseConnection::last_insert_id() {
    return mysql_insert_id(conn_);
}

int DatabaseConnection::affected_rows() {
    return mysql_affected_rows(conn_);
}

void init_pool() {
    DatabasePool::instance().init();
}

std::shared_ptr<DatabaseConnection> get_pool() {
    return DatabasePool::instance().acquire();
}

void close_pool() {
    DatabasePool::instance().close();
}

std::unique_ptr<DatabaseConnection> get_sync_conn() {
    MYSQL* conn = mysql_init(nullptr);
    if (!conn) {
        throw DatabaseException("无法初始化 MySQL 连接");
    }
    
    if (!mysql_real_connect(conn, MYSQL_HOST.c_str(), MYSQL_USER.c_str(),
                           MYSQL_PASSWORD.c_str(), MYSQL_DB.c_str(), MYSQL_PORT, nullptr, 0)) {
        mysql_close(conn);
        throw DatabaseException(std::string("连接数据库失败: ") + mysql_error(conn));
    }
    
    mysql_set_character_set(conn, "utf8mb4");
    
    return std::unique_ptr<DatabaseConnection>(new DatabaseConnection(conn));
}

} // namespace core