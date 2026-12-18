export default {
  "id": "sensor.joystick",
  "canonicalId": "sensor.joystick",
  "label": "2-Axis Analog Joystick",
  "category": "sensor",
  "breadboardMountable": true,
  "width": 144,
  "height": 131,
  "imageUrl": "/components/joystick-module.png",
  "hitbox": {
    "x": 12,
    "y": 16,
    "width": 121,
    "height": 100
  },
  "ports": {
    "gnd": {
      "x": 50.4,
      "y": 123.4,
      "label": "GND"
    },
    "vcc": {
      "x": 61.2,
      "y": 123.4,
      "label": "+5V"
    },
    "vrx": {
      "x": 71.9,
      "y": 123.4,
      "label": "VRx"
    },
    "vry": {
      "x": 82.6,
      "y": 123.4,
      "label": "VRy"
    },
    "sw": {
      "x": 93.4,
      "y": 123.4,
      "label": "SW"
    }
  },
  "defaultParameters": {
    "x": 0.5,
    "y": 0.5,
    "pressed": 0
  }
};
