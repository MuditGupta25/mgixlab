export default {
  "id": "sensor.vl53l0x",
  "canonicalId": "sensor.vl53l0x",
  "label": "VL53L0X ToF Laser Distance",
  "category": "sensor",
  "breadboardMountable": true,
  "width": 132,
  "height": 71,
  "imageUrl": "/components/vl53l0x.png",
  "defaultParameters": {
    "distance_mm": 250,
    "i2c_address": 41
  },
  "hitbox": {
    "x": 4,
    "y": 4,
    "width": 124,
    "height": 51
  },
  "ports": {
    "vcc": {
      "x": 33.7,
      "y": 62.3,
      "label": "VCC",
      "side": "bottom"
    },
    "gnd": {
      "x": 46.6,
      "y": 62.3,
      "label": "GND",
      "side": "bottom"
    },
    "scl": {
      "x": 59.5,
      "y": 62.3,
      "label": "SCL",
      "side": "bottom"
    },
    "sda": {
      "x": 72.4,
      "y": 62.3,
      "label": "SDA",
      "side": "bottom"
    },
    "gpio1": {
      "x": 85.2,
      "y": 62.3,
      "label": "GPIO1",
      "side": "bottom"
    },
    "xshut": {
      "x": 98.1,
      "y": 62.3,
      "label": "XSHUT",
      "side": "bottom"
    }
  }
};
