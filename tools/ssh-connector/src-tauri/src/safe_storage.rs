use keyring::{Entry, Error as KeyringError};

#[derive(Clone)]
pub struct SafeStorage;

impl SafeStorage {
    pub fn new() -> Self {
        SafeStorage
    }

    pub fn get_password(&self, server_id: &str) -> Result<String, KeyringError> {
        let entry = Entry::new("ssh-connector", server_id)?;
        entry.get_password()
    }

    pub fn save_password(&self, server_id: &str, password: &str) -> Result<(), KeyringError> {
        let entry = Entry::new("ssh-connector", server_id)?;
        entry.set_password(password)
    }

    pub fn delete_password(&self, server_id: &str) -> Result<(), KeyringError> {
        let entry = Entry::new("ssh-connector", server_id)?;
        entry.delete_password()
    }
}

impl Default for SafeStorage {
    fn default() -> Self {
        SafeStorage::new()
    }
}
