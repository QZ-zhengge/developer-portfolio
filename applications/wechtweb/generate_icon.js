const { Jimp, rgbaToInt } = require('jimp');

async function generateIcon() {
  const size = 256;
  const image = new Jimp({ width: size, height: size, color: 0x00000000 });

  const center = size / 2;
  
  // 外圈圆环
  const ringRadius = 100;
  const ringWidth = 12;
  
  for (let y = Math.floor(center - ringRadius); y <= Math.floor(center + ringRadius); y++) {
    for (let x = Math.floor(center - ringRadius); x <= Math.floor(center + ringRadius); x++) {
      const dist = Math.sqrt((x - center) ** 2 + (y - center) ** 2);
      if (dist >= ringRadius - ringWidth/2 && dist <= ringRadius + ringWidth/2) {
        let brightness = y <= center + 10 ? (y < center - 30 ? 1.0 : 0.85) : 0.7;
        let r = Math.floor(76 * brightness);
        let g = Math.floor(175 * brightness);
        let b = Math.floor(80 * brightness);
        image.setPixelColor(rgbaToInt(r, g, b, 255), x, y);
      }
    }
  }

  // 中心圆背景
  const innerRadius = 50;
  const darkColor = rgbaToInt(30, 30, 46, 255);
  for (let y = Math.floor(center - innerRadius); y <= Math.floor(center + innerRadius); y++) {
    for (let x = Math.floor(center - innerRadius); x <= Math.floor(center + innerRadius); x++) {
      const dist = Math.sqrt((x - center) ** 2 + (y - center) ** 2);
      if (dist <= innerRadius) {
        image.setPixelColor(darkColor, x, y);
      }
    }
  }

  // 极简脚印
  const footY = center - 10;
  const footWidth = 18;
  const footHeight = 28;
  const white = rgbaToInt(255, 255, 255, 255);
  
  // 左脚印
  const leftFootX = center - 22;
  for (let y = Math.floor(footY - 5); y <= Math.floor(footY + footHeight - 10); y++) {
    for (let x = Math.floor(leftFootX - footWidth/2); x <= Math.floor(leftFootX + footWidth/2); x++) {
      const dy = (y - (footY + 5)) / (footHeight - 15);
      const dx = (x - leftFootX) / (footWidth/2);
      if (dx*dx + dy*dy * 2 <= 1) {
        image.setPixelColor(white, x, y);
      }
    }
  }
  const heelY = footY + footHeight - 5;
  for (let y = Math.floor(heelY - 8); y <= Math.floor(heelY + 8); y++) {
    for (let x = Math.floor(leftFootX - 8); x <= Math.floor(leftFootX + 8); x++) {
      const dist = Math.sqrt((x - leftFootX) ** 2 + (y - heelY) ** 2);
      if (dist <= 8) {
        image.setPixelColor(white, x, y);
      }
    }
  }

  // 右脚印
  const rightFootX = center + 22;
  for (let y = Math.floor(footY - 5); y <= Math.floor(footY + footHeight - 10); y++) {
    for (let x = Math.floor(rightFootX - footWidth/2); x <= Math.floor(rightFootX + footWidth/2); x++) {
      const dy = (y - (footY + 5)) / (footHeight - 15);
      const dx = (x - rightFootX) / (footWidth/2);
      if (dx*dx + dy*dy * 2 <= 1) {
        image.setPixelColor(white, x, y);
      }
    }
  }
  for (let y = Math.floor(heelY - 8); y <= Math.floor(heelY + 8); y++) {
    for (let x = Math.floor(rightFootX - 8); x <= Math.floor(rightFootX + 8); x++) {
      const dist = Math.sqrt((x - rightFootX) ** 2 + (y - heelY) ** 2);
      if (dist <= 8) {
        image.setPixelColor(white, x, y);
      }
    }
  }

  // 科技感亮点
  const cyan = rgbaToInt(0, 245, 255, 200);
  for (let i = 0; i < 3; i++) {
    const sparkX = center + 70 + i * 8;
    const sparkY = center - 70 - i * 8;
    const sparkSize = 3 - i;
    for (let y = Math.floor(sparkY - sparkSize); y <= Math.floor(sparkY + sparkSize); y++) {
      for (let x = Math.floor(sparkX - sparkSize); x <= Math.floor(sparkX + sparkSize); x++) {
        const dist = Math.sqrt((x - sparkX) ** 2 + (y - sparkY) ** 2);
        if (dist <= sparkSize) {
          image.setPixelColor(cyan, x, y);
        }
      }
    }
  }

  await image.write('Z:/.qclaw/Wechtweb/images/app-icon.png');
  console.log('✅ 图标已生成: Z:/.qclaw/Wechtweb/images/app-icon.png');
}

generateIcon().catch(console.error);