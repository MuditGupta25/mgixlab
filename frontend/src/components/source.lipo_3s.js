export default {
  "id": "source.lipo_3s",
  "canonicalId": "source.lipo_3s",
  "label": "3S LiPo Battery Pack (11.1V)",
  "category": "source",
  "breadboardMountable": false,
  "width": 176,
  "height": 49,
  "imageUrl": "/components/lipo-pack-3s.png",
  "defaultParameters": {
    "voltage": 11.1,
    "internal_resistance": 0.03,
    "capacity_mah": 2200
  },
  "hitbox": {
    "x": 4,
    "y": 2,
    "width": 137,
    "height": 45
  },
  "ports": {
    "positive": {
      "x": 167.4,
      "y": 12.7,
      "label": "XT60 +",
      "side": "right"
    },
    "negative": {
      "x": 167.4,
      "y": 20.2,
      "label": "XT60 -",
      "side": "right"
    },
    "bal_neg": {
      "x": 144.9,
      "y": 39.6,
      "label": "B-",
      "side": "bottom"
    },
    "bal_1": {
      "x": 152.6,
      "y": 39.6,
      "label": "B1",
      "side": "bottom"
    },
    "bal_2": {
      "x": 160.3,
      "y": 39.6,
      "label": "B2",
      "side": "bottom"
    },
    "bal_pos": {
      "x": 168.1,
      "y": 39.6,
      "label": "B+",
      "side": "bottom"
    }
  }
};
