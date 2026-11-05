const fs = require('fs');
const path = require('path');
const https = require('https');

const iconDir = path.join(__dirname, 'src-tauri', 'icons');
if (!fs.existsSync(iconDir)) {
  fs.mkdirSync(iconDir, { recursive: true });
}

const url = 'https://raw.githubusercontent.com/tauri-apps/tauri/dev/examples/api/src-tauri/icons/icon.ico';

const file = fs.createWriteStream(path.join(iconDir, 'icon.ico'));

https.get(url, (response) => {
  response.pipe(file);
  file.on('finish', () => {
    file.close();
    console.log('Icon downloaded successfully');
  });
}).on('error', (err) => {
  fs.unlink(path.join(iconDir, 'icon.ico'), () => {});
  console.error('Error downloading icon:', err);
});
