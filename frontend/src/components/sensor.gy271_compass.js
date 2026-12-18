export default {
  "id": "sensor.gy271_compass",
  "canonicalId": "sensor.gy271_compass",
  "label": "GY-271 3-Axis Compass",
  "category": "sensor",
  "breadboardMountable": true,
  "width": 104,
  "height": 97,
  "imageUrl": "/components/gy271-compass.png",
  "defaultParameters": {
    "heading_deg": 0,
    "i2c_address": 13
  },
  "hitbox": {
    "x": 4,
    "y": 4,
    "width": 96,
    "height": 70
  },
  "ports": {
    "vcc": {
      "x": 16.7,
      "y": 85.9,
      "label": "VCC",
      "side": "bottom"
    },
    "gnd": {
      "x": 34.3,
      "y": 85.9,
      "label": "GND",
      "side": "bottom"
    },
    "scl": {
      "x": 51.9,
      "y": 85.9,
      "label": "SCL",
      "side": "bottom"
    },
    "sda": {
      "x": 69.5,
      "y": 85.9,
      "label": "SDA",
      "side": "bottom"
    },
    "drdy": {
      "x": 87.1,
      "y": 85.9,
      "label": "DRDY",
      "side": "bottom"
    }
  }
};
