export default {
  "id": "sensor.analog",
  "canonicalId": "sensor.analog",
  "label": "Analog Sensor",
  "category": "sensor",
  "breadboardMountable": true,
  "width": 102,
  "height": 92,
  "imageUrl": "/components/analog-sensor.png",
  "hitbox": {
    "x": 14,
    "y": 12,
    "width": 74,
    "height": 54
  },
  "ports": {
    "out": {
      "x": 38,
      "y": 66,
      "label": "OUT (S)",
      "role": "analog",
      "side": "bottom"
    },
    "vcc": {
      "x": 50,
      "y": 66,
      "label": "VCC (+)",
      "role": "power",
      "side": "bottom"
    },
    "gnd": {
      "x": 62,
      "y": 66,
      "label": "GND (-)",
      "role": "ground",
      "side": "bottom"
    }
  }
};
