use serde_json::{self, Value};
use std::fs::{self, File};
use std::io::{self, BufReader, BufWriter};
use std::path::PathBuf;
use std::sync::Arc;
use dirs::data_local_dir;

#[derive(Clone)]
pub struct ServerStore {
    file_path: Arc<PathBuf>,
}

impl ServerStore {
    pub fn new() -> Self {
        let mut path = data_local_dir().unwrap_or_else(|| PathBuf::from("."));
        path.push("ssh-connector");
        fs::create_dir_all(&path).unwrap_or_default();
        path.push("servers.json");
        ServerStore { file_path: Arc::new(path) }
    }

    pub fn get_servers(&self) -> Result<Vec<Value>, io::Error> {
        if !self.file_path.exists() {
            return Ok(Vec::new());
        }
        let file = File::open(&*self.file_path)?;
        let reader = BufReader::new(file);
        let servers: Vec<Value> = serde_json::from_reader(reader)?;
        Ok(servers)
    }

    pub fn save_server(&self, server: &Value) -> Result<(), io::Error> {
        let mut servers = self.get_servers()?;
        let server_id = server.get("id").and_then(|v| v.as_str()).unwrap_or("");
        
        if let Some(index) = servers.iter_mut().position(|s| {
            s.get("id").and_then(|v| v.as_str()) == Some(server_id)
        }) {
            servers[index] = server.clone();
        } else {
            servers.push(server.clone());
        }
        
        let file = File::create(&*self.file_path)?;
        let writer = BufWriter::new(file);
        serde_json::to_writer_pretty(writer, &servers)?;
        Ok(())
    }

    pub fn delete_server(&self, id: &str) -> Result<(), io::Error> {
        let mut servers = self.get_servers()?;
        servers.retain(|s| {
            s.get("id").and_then(|v| v.as_str()) != Some(id)
        });
        
        let file = File::create(&*self.file_path)?;
        let writer = BufWriter::new(file);
        serde_json::to_writer_pretty(writer, &servers)?;
        Ok(())
    }

    pub fn get_server(&self, id: &str) -> Result<Option<Value>, io::Error> {
        let servers = self.get_servers()?;
        let server = servers.into_iter().find(|s| {
            s.get("id").and_then(|v| v.as_str()) == Some(id)
        });
        Ok(server)
    }
}

impl Default for ServerStore {
    fn default() -> Self {
        ServerStore::new()
    }
}
