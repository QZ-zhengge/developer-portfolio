const jimp = require('jimp');
console.log('Exports:', Object.keys(jimp));
console.log('Jimp type:', typeof jimp.Jimp);
const img = new jimp.Jimp({ width: 10, height: 10, color: 0xFFFFFFFF });
console.log('Sample color:', img.getPixelColor(0, 0));