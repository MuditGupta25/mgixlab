export default {
  "id": "semiconductor.opamp_ideal",
  "canonicalId": "semiconductor.opamp_ideal",
  "label": "Ideal Op-Amp",
  "category": "semiconductor",
  "breadboardMountable": false,
  "width": 81,
  "height": 72,
  "imageUrl": "/components/opamp-ic.png",
  "hitbox": {
    "x": 14,
    "y": 12,
    "width": 84,
    "height": 60
  },
  "ports": {
    "offset_n1": {
      "x": 7.2,
      "y": 68.8,
      "label": "OFFSET_N1",
      "role": "analog",
      "side": "bottom"
    },
    "inverting": {
      "x": 29.3,
      "y": 68.8,
      "label": "IN-",
      "role": "analog",
      "side": "bottom"
    },
    "non_inverting": {
      "x": 51.6,
      "y": 68.8,
      "label": "IN+",
      "role": "analog",
      "side": "bottom"
    },
    "negative_supply": {
      "x": 73.7,
      "y": 68.8,
      "label": "V-",
      "role": "power",
      "side": "bottom"
    },
    "nc": {
      "x": 7.2,
      "y": 3.2,
      "label": "NC",
      "role": "nc",
      "side": "top"
    },
    "positive_supply": {
      "x": 29.3,
      "y": 3.2,
      "label": "V+",
      "role": "power",
      "side": "top"
    },
    "output": {
      "x": 51.6,
      "y": 3.2,
      "label": "OUT",
      "role": "analog",
      "side": "top"
    },
    "offset_n2": {
      "x": 73.7,
      "y": 3.2,
      "label": "OFFSET_N2",
      "role": "analog",
      "side": "top"
    }
  }
};
