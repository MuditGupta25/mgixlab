export default {
  "id": "sensor.soil_moisture",
  "canonicalId": "sensor.soil_moisture",
  "label": "Soil Moisture Sensor",
  "category": "sensor",
  "breadboardMountable": true,
  "width": 52,
  "height": 152,
  "imageUrl": "/components/soil-moisture.png",
  "hitbox": {
    "x": 16,
    "y": 26,
    "width": 64,
    "height": 90
  },
  "ports": {
    "vcc": {
      "x": 17.1,
      "y": 3.9,
      "label": "VCC",
      "role": "power",
      "side": "top"
    },
    "gnd": {
      "x": 23,
      "y": 3.9,
      "label": "GND",
      "role": "ground",
      "side": "top"
    },
    "do": {
      "x": 28.8,
      "y": 3.9,
      "label": "DO",
      "role": "digital",
      "side": "top"
    },
    "out": {
      "x": 34.7,
      "y": 3.9,
      "label": "AO",
      "role": "analog",
      "side": "top"
    }
  }
};
