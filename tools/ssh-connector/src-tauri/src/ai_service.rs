#[derive(Clone)]
pub struct AiService;

impl AiService {
    pub fn new() -> Self {
        AiService
    }

    pub fn analyze(&self, _input: &str) -> Result<String, String> {
        Ok(String::from("AI功能开发中..."))
    }

    #[allow(dead_code)]
    pub fn suggest_command(&self, _context: &str) -> Result<String, String> {
        Ok(String::from("AI功能开发中..."))
    }
}

impl Default for AiService {
    fn default() -> Self {
        AiService::new()
    }
}
