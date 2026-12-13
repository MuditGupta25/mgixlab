export default {
  "id": "source.clock",
  "canonicalId": "source.clock",
  "label": "Clock Generator",
  "category": "source",
  "breadboardMountable": true,
  "width": 104,
  "height": 84,
  "imageUrl": "/components/clock-generator.png",
  "hitbox": {
    "x": 12,
    "y": 12,
    "width": 80,
    "height": 48
  },
  "ports": {
    "en": {
      "x": 13.8,
      "y": 3.4,
      "label": "EN",
      "role": "control",
      "side": "top"
    },
    "vcc": {
      "x": 90.1,
      "y": 3.4,
      "label": "VCC",
      "role": "power",
      "side": "top"
    },
    "gnd": {
      "x": 13.8,
      "y": 80.6,
      "label": "GND",
      "role": "ground",
      "side": "bottom"
    },
    "out": {
      "x": 90.1,
      "y": 80.6,
      "label": "OUT",
      "role": "clock",
      "side": "bottom"
    }
  }
};
