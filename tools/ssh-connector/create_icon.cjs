const fs = require('fs');
const path = require('path');

const iconDir = path.join(__dirname, 'src-tauri', 'icons');
if (!fs.existsSync(iconDir)) {
  fs.mkdirSync(iconDir, { recursive: true });
}

const pixels = [];
for (let y = 0; y < 16; y++) {
  for (let x = 0; x < 16; x++) {
    if ((x > 3 && x < 12) && (y > 3 && y < 12)) {
      pixels.push(0x3B, 0x82, 0xF6);
    } else {
      pixels.push(0x1E, 0x29, 0x3B);
    }
  }
}

const bmpSize = 54 + pixels.length;
const icoHeader = Buffer.alloc(6);
icoHeader[0] = 0x00; icoHeader[1] = 0x00;
icoHeader[2] = 0x01; icoHeader[3] = 0x00;
icoHeader[4] = 0x01; icoHeader[5] = 0x00;

const dirEntry = Buffer.alloc(16);
dirEntry[0] = 16; dirEntry[1] = 16;
dirEntry[2] = 0; dirEntry[3] = 0;
dirEntry[4] = 1; dirEntry[5] = 0;
dirEntry[6] = 24; dirEntry[7] = 0;
const offset = 22;
dirEntry.writeUInt32LE(bmpSize, 8);
dirEntry.writeUInt32LE(offset, 12);

const bmpHeader = Buffer.alloc(54);
bmpHeader.write('BM', 0);
bmpHeader.writeUInt32LE(bmpSize, 2);
bmpHeader.writeUInt32LE(0, 6);
bmpHeader.writeUInt32LE(54, 10);
bmpHeader.writeUInt32LE(40, 14);
bmpHeader.writeInt32LE(16, 18);
bmpHeader.writeInt32LE(16, 22);
bmpHeader.writeUInt16LE(1, 26);
bmpHeader.writeUInt16LE(24, 28);
bmpHeader.writeUInt32LE(0, 30);
bmpHeader.writeUInt32LE(pixels.length, 34);
bmpHeader.writeInt32LE(0, 38);
bmpHeader.writeInt32LE(0, 42);
bmpHeader.writeUInt32LE(0, 46);
bmpHeader.writeUInt32LE(0, 50);

const icoData = Buffer.concat([icoHeader, dirEntry, bmpHeader, Buffer.from(pixels)]);

fs.writeFileSync(path.join(iconDir, 'icon.ico'), icoData);
console.log('Icon created successfully');
