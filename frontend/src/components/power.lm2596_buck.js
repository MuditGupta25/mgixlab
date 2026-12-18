export default {
  "id": "power.lm2596_buck",
  "canonicalId": "power.lm2596_buck",
  "label": "LM2596 Buck Converter",
  "category": "source",
  "breadboardMountable": false,
  "width": 156,
  "height": 78,
  "imageUrl": "/components/lm2596-buck.png",
  "defaultParameters": {
    "vout_target": 5.0,
    "dropout": 1.2,
    "efficiency": 0.92
  },
  "hitbox": {
    "x": 16,
    "y": 4,
    "width": 124,
    "height": 70
  },
  "ports": {
    "in_pos": {
      "x": 10.5,
      "y": 12.3,
      "label": "IN+",
      "side": "left"
    },
    "in_neg": {
      "x": 10.5,
      "y": 65.5,
      "label": "IN-",
      "side": "left"
    },
    "out_pos": {
      "x": 145.3,
      "y": 12.3,
      "label": "OUT+",
      "side": "right"
    },
    "out_neg": {
      "x": 145.3,
      "y": 65.5,
      "label": "OUT-",
      "side": "right"
    }
  }
};
