export default {
  "id": "ic.adc",
  "canonicalId": "ic.adc",
  "label": "ADC Converter Module",
  "category": "ic",
  "breadboardMountable": true,
  "width": 112,
  "height": 72,
  "imageUrl": "/components/adc-module.png",
  "hitbox": {
    "x": 10,
    "y": 12,
    "width": 84,
    "height": 46
  },
  "ports": {
    "vdd": {
      "x": 12.8,
      "y": 4.7,
      "label": "VDD",
      "role": "power",
      "side": "top"
    },
    "gnd": {
      "x": 22.9,
      "y": 4.7,
      "label": "GND",
      "role": "ground",
      "side": "top"
    },
    "clk": {
      "x": 33.1,
      "y": 4.7,
      "label": "SCL",
      "role": "clock",
      "side": "top"
    },
    "dout": {
      "x": 43.2,
      "y": 4.7,
      "label": "SDA",
      "role": "digital",
      "side": "top"
    },
    "addr": {
      "x": 53.4,
      "y": 4.7,
      "label": "ADDR",
      "role": "input",
      "side": "top"
    },
    "alrt": {
      "x": 63.5,
      "y": 4.7,
      "label": "ALRT",
      "role": "output",
      "side": "top"
    },
    "vin": {
      "x": 33.2,
      "y": 64.6,
      "label": "A0",
      "role": "analog",
      "side": "bottom"
    },
    "a1": {
      "x": 43.3,
      "y": 64.6,
      "label": "A1",
      "role": "analog",
      "side": "bottom"
    },
    "a2": {
      "x": 53.5,
      "y": 64.6,
      "label": "A2",
      "role": "analog",
      "side": "bottom"
    },
    "a3": {
      "x": 63.6,
      "y": 64.6,
      "label": "A3",
      "role": "analog",
      "side": "bottom"
    }
  }
};
