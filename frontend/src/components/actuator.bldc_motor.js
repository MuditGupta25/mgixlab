export default {
  "id": "actuator.bldc_motor",
  "canonicalId": "actuator.bldc_motor",
  "label": "BLDC Brushless Motor",
  "category": "actuator",
  "breadboardMountable": false,
  "width": 77,
  "height": 138,
  "imageUrl": "/components/bldc-motor.png",
  "defaultParameters": {
    "kv": 1000,
    "phase_resistance": 1.0,
    "preview_rpm": 0
  },
  "hitbox": {
    "x": 4,
    "y": 4,
    "width": 69,
    "height": 86
  },
  "ports": {
    "u": {
      "x": 29.2,
      "y": 136.5,
      "label": "U",
      "side": "bottom"
    },
    "v": {
      "x": 38.4,
      "y": 136.5,
      "label": "V",
      "side": "bottom"
    },
    "w": {
      "x": 47.6,
      "y": 136.5,
      "label": "W",
      "side": "bottom"
    }
  }
};
