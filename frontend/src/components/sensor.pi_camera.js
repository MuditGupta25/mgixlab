export default {
  "id": "sensor.pi_camera",
  "canonicalId": "sensor.pi_camera",
  "label": "Pi Camera Module (CSI)",
  "category": "sensor",
  "breadboardMountable": false,
  "width": 49,
  "height": 132,
  "imageUrl": "/components/pi-camera-module.png",
  "defaultParameters": {
    "active": 0,
    "resolution": "1080p",
    "fps": 30
  },
  "hitbox": {
    "x": 2,
    "y": 2,
    "width": 45,
    "height": 73
  },
  "ports": {
    "vcc": {
      "x": 13.1,
      "y": 130.6,
      "label": "3V3",
      "side": "bottom"
    },
    "gnd": {
      "x": 18.8,
      "y": 130.6,
      "label": "GND",
      "side": "bottom"
    },
    "scl": {
      "x": 24.4,
      "y": 130.6,
      "label": "SCL",
      "side": "bottom"
    },
    "sda": {
      "x": 30.1,
      "y": 130.6,
      "label": "SDA",
      "side": "bottom"
    },
    "csi": {
      "x": 35.7,
      "y": 130.6,
      "label": "CSI",
      "side": "bottom"
    }
  }
};
