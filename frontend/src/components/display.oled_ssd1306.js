export default {
  "id": "display.oled_ssd1306",
  "canonicalId": "display.oled_ssd1306",
  "defaultParameters": {
    "i2c_address": 60,
    "brightness": 100
  },
  "label": "OLED 128x64 (SSD1306)",
  "category": "display",
  "breadboardMountable": true,
  "width": 116,
  "height": 104,
  "imageUrl": "/components/oled-ssd1306.png",
  "hitbox": {
    "x": 10,
    "y": 20,
    "width": 96,
    "height": 76
  },
  "ports": {
    "gnd": {
      "x": 35.5,
      "y": 10,
      "label": "GND"
    },
    "vcc": {
      "x": 50.5,
      "y": 10,
      "label": "VCC"
    },
    "scl": {
      "x": 65.5,
      "y": 10,
      "label": "SCL"
    },
    "sda": {
      "x": 80.5,
      "y": 10,
      "label": "SDA"
    }
  }
};
