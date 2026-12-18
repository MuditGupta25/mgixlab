import { useEffect, useState } from "react";
import { getComponentSpec } from "../components/index.js";

const SKIP_IDS = new Set([
  "physical.breadboard_830",
  "physical.perfboard",
  "breadboard.perfboard",
]);

const OVERRIDE_ALIAS_SOURCE = {
  "switch.relay_5v": "actuator.relay_5v",
  "interface.uart": "communication.uart",
  "driver.l298n_module": "driver.l298n",
  "ic.l298n": "driver.l298n",
};

const PRECALIBRATED = {
  "actuator.buzzer": {
    "width": 81,
    "height": 129,
    "origWidth": 81,
    "origHeight": 129,
    "trim": {
      "x": 256,
      "y": 101,
      "w": 512,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 14.9,
        "y": 116.4,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 66,
        "y": 127.1,
        "label": "NEGATIVE"
      }
    }
  },
  "actuator.dc_motor": {
    "width": 159,
    "height": 75,
    "origWidth": 159,
    "origHeight": 75,
    "trim": {
      "x": 101,
      "y": 318,
      "w": 822,
      "h": 388,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 4,
        "y": 22.2,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 4,
        "y": 52.6,
        "label": "NEGATIVE"
      }
    }
  },
  "actuator.relay_5v": {
    "width": 153,
    "height": 80,
    "origWidth": 153,
    "origHeight": 80,
    "trim": {
      "x": 23,
      "y": 11,
      "w": 822,
      "h": 428,
      "imgW": 868,
      "imgH": 450
    },
    "ports": {
      "vcc": {
        "x": 148.4,
        "y": 22.4,
        "label": "VCC"
      },
      "gnd": {
        "x": 148.4,
        "y": 40,
        "label": "GND"
      },
      "in": {
        "x": 148.4,
        "y": 57.6,
        "label": "IN"
      },
      "no": {
        "x": 148.4,
        "y": 57.6,
        "label": "NO"
      },
      "com": {
        "x": 148.4,
        "y": 57.6,
        "label": "COM"
      },
      "nc": {
        "x": 148.4,
        "y": 57.6,
        "label": "NC"
      }
    }
  },
  "actuator.servo": {
    "width": 165,
    "height": 57,
    "origWidth": 183,
    "origHeight": 63,
    "trim": {
      "x": 2,
      "y": 335,
      "w": 1020,
      "h": 354,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 3.3,
        "y": 20.5,
        "label": "GND"
      },
      "vcc": {
        "x": 3.3,
        "y": 28.4,
        "label": "VCC"
      },
      "signal": {
        "x": 3.3,
        "y": 36.4,
        "label": "SIGNAL"
      }
    }
  },
  "actuator.servo_motor": {
    "width": 165,
    "height": 61,
    "origWidth": 182,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 323,
      "w": 1020,
      "h": 378,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
          "gnd": {
                "x": 2.2,
                "y": 25.0,
                "label": "GND"
          },
          "vcc": {
                "x": 2.2,
                "y": 30.4,
                "label": "VCC"
          },
          "signal": {
                "x": 2.2,
                "y": 35.8,
                "label": "SIGNAL"
          }
    }
  },
  "actuator.solenoid": {
    "width": 166,
    "height": 36,
    "origWidth": 221,
    "origHeight": 48,
    "trim": {
      "x": 23,
      "y": 4,
      "w": 822,
      "h": 178,
      "imgW": 868,
      "imgH": 186
    },
    "ports": {
      "positive": {
        "x": 3.3,
        "y": 13.1,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 3.3,
        "y": 22.6,
        "label": "NEGATIVE"
      }
    }
  },
  "actuator.stepper": {
    "width": 90,
    "height": 154,
    "origWidth": 90,
    "origHeight": 154,
    "trim": {
      "x": 215,
      "y": 2,
      "w": 594,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a1": {
        "x": 36.8,
        "y": 149.4,
        "label": "A1"
      },
      "a2": {
        "x": 42.2,
        "y": 149.4,
        "label": "A2"
      },
      "b1": {
        "x": 47.7,
        "y": 149.4,
        "label": "B1"
      },
      "b2": {
        "x": 53,
        "y": 149.4,
        "label": "B2"
      }
    }
  },
  "audio.buzzer": {
    "width": 81,
    "height": 129,
    "origWidth": 81,
    "origHeight": 129,
    "trim": {
      "x": 256,
      "y": 101,
      "w": 512,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 14.9,
        "y": 116.4,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 66,
        "y": 127.1,
        "label": "NEGATIVE"
      }
    }
  },
  "communication.uart": {
    "width": 144,
    "height": 55,
    "origWidth": 144,
    "origHeight": 55,
    "trim": {
      "x": 2,
      "y": 318,
      "w": 1020,
      "h": 388,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "label": "5V",
        "x": 137.9,
        "y": 13.3
      },
      "3v3": {
        "label": "3V3",
        "x": 137.8,
        "y": 21.7
      },
      "gnd": {
        "label": "GND",
        "x": 137.9,
        "y": 30.1
      },
      "tx": {
        "label": "TXD",
        "x": 137.8,
        "y": 38.5
      },
      "rx": {
        "label": "RXD",
        "x": 137.9,
        "y": 47
      }
    }
  },
  "display.lcd_16x2": {
    "width": 276,
    "height": 125,
    "origWidth": 276,
    "origHeight": 125,
    "trim": {
      "x": 101,
      "y": 326,
      "w": 822,
      "h": 372,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 22.5,
        "y": 9.4,
        "label": "GND"
      },
      "vcc": {
        "x": 31.2,
        "y": 9.4,
        "label": "VCC"
      },
      "vo": {
        "x": 40,
        "y": 9.4,
        "label": "VO"
      },
      "rs": {
        "x": 48.9,
        "y": 9.4,
        "label": "RS"
      },
      "rw": {
        "x": 57.6,
        "y": 9.4,
        "label": "RW"
      },
      "en": {
        "x": 66.3,
        "y": 9.4,
        "label": "EN"
      },
      "d0": {
        "x": 75,
        "y": 9.4,
        "label": "D0"
      },
      "d1": {
        "x": 83.8,
        "y": 9.4,
        "label": "D1"
      },
      "d2": {
        "x": 92.5,
        "y": 9.4,
        "label": "D2"
      },
      "d3": {
        "x": 101.2,
        "y": 9.4,
        "label": "D3"
      },
      "d4": {
        "x": 110,
        "y": 9.4,
        "label": "D4"
      },
      "d5": {
        "x": 118.7,
        "y": 9.4,
        "label": "D5"
      },
      "d6": {
        "x": 127.4,
        "y": 9.4,
        "label": "D6"
      },
      "d7": {
        "x": 136.2,
        "y": 9.4,
        "label": "D7"
      },
      "led_a": {
        "x": 144.9,
        "y": 9.4,
        "label": "LED_A"
      },
      "led_k": {
        "x": 153.6,
        "y": 9.4,
        "label": "LED_K"
      }
    }
  },
  "display.lcd_character": {
    "width": 276,
    "height": 125,
    "origWidth": 276,
    "origHeight": 125,
    "trim": {
      "x": 101,
      "y": 326,
      "w": 822,
      "h": 372,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 22.5,
        "y": 9.4,
        "label": "GND"
      },
      "vcc": {
        "x": 31.2,
        "y": 9.4,
        "label": "VCC"
      },
      "vo": {
        "x": 40,
        "y": 9.4,
        "label": "VO"
      },
      "rs": {
        "x": 48.9,
        "y": 9.4,
        "label": "RS"
      },
      "rw": {
        "x": 57.6,
        "y": 9.4,
        "label": "RW"
      },
      "en": {
        "x": 66.3,
        "y": 9.4,
        "label": "EN"
      },
      "d0": {
        "x": 75,
        "y": 9.4,
        "label": "D0"
      },
      "d1": {
        "x": 83.8,
        "y": 9.4,
        "label": "D1"
      },
      "d2": {
        "x": 92.5,
        "y": 9.4,
        "label": "D2"
      },
      "d3": {
        "x": 101.2,
        "y": 9.4,
        "label": "D3"
      },
      "d4": {
        "x": 110,
        "y": 9.4,
        "label": "D4"
      },
      "d5": {
        "x": 118.7,
        "y": 9.4,
        "label": "D5"
      },
      "d6": {
        "x": 127.4,
        "y": 9.4,
        "label": "D6"
      },
      "d7": {
        "x": 136.2,
        "y": 9.4,
        "label": "D7"
      },
      "led_a": {
        "x": 144.9,
        "y": 9.4,
        "label": "LED_A"
      },
      "led_k": {
        "x": 153.6,
        "y": 9.4,
        "label": "LED_K"
      }
    }
  },
  "display.neopixel_ring_12": {
    "width": 112,
    "height": 138,
    "origWidth": 112,
    "origHeight": 138,
    "trim": {
      "x": 18,
      "y": 23,
      "w": 668,
      "h": 822,
      "imgW": 704,
      "imgH": 868
    },
    "ports": {
      "vcc": {
        "x": 44.7,
        "y": 127,
        "label": "VCC"
      },
      "gnd": {
        "x": 52.2,
        "y": 127,
        "label": "GND"
      },
      "din": {
        "x": 59.6,
        "y": 127,
        "label": "DIN"
      },
      "dout": {
        "x": 67,
        "y": 127,
        "label": "DOUT"
      }
    }
  },
  "display.oled_ssd1306": {
    "width": 109,
    "height": 111,
    "origWidth": 109,
    "origHeight": 111,
    "trim": {
      "x": 23,
      "y": 23,
      "w": 808,
      "h": 822,
      "imgW": 854,
      "imgH": 868
    },
    "ports": {
      "gnd": { "x": 39.4, "y": 104.6, "label": "GND" },
      "vcc": { "x": 49.1, "y": 104.6, "label": "VCC" },
      "scl": { "x": 59.1, "y": 104.9, "label": "SCL" },
      "sda": { "x": 69.1, "y": 104.9, "label": "SDA" }
    }
  },
  "display.rgb_led": {
    "width": 32,
    "height": 192,
    "origWidth": 49,
    "origHeight": 291,
    "trim": {
      "x": 3,
      "y": 23,
      "w": 137,
      "h": 822,
      "imgW": 143,
      "imgH": 868
    },
    "ports": {
      "red": {
        "x": 4,
        "y": 173.8,
        "label": "RED"
      },
      "cathode": {
        "x": 11.2,
        "y": 189.1,
        "label": "CATHODE"
      },
      "green": {
        "x": 18.5,
        "y": 173.8,
        "label": "GREEN"
      },
      "blue": {
        "x": 25.6,
        "y": 173.8,
        "label": "BLUE"
      }
    }
  },
  "display.seven_segment": {
    "width": 82,
    "height": 147,
    "origWidth": 82,
    "origHeight": 147,
    "trim": {
      "x": 284,
      "y": 101,
      "w": 456,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "dg": {
        "x": 8,
        "y": 5.9,
        "label": "DG"
      },
      "df": {
        "x": 24.5,
        "y": 5.9,
        "label": "DF"
      },
      "com_top": {
        "x": 40.9,
        "y": 5.9,
        "label": "COM_TOP"
      },
      "da": {
        "x": 57.3,
        "y": 5.9,
        "label": "DA"
      },
      "db": {
        "x": 73.8,
        "y": 5.9,
        "label": "DB"
      },
      "de": {
        "x": 8,
        "y": 141.1,
        "label": "DE"
      },
      "dd": {
        "x": 24.5,
        "y": 141.1,
        "label": "DD"
      },
      "com": {
        "x": 40.9,
        "y": 141.1,
        "label": "COM"
      },
      "dc": {
        "x": 57.3,
        "y": 141.1,
        "label": "DC"
      },
      "dp": {
        "x": 73.8,
        "y": 141.1,
        "label": "DP"
      }
    }
  },
  "driver.l298n": {
    "width": 152,
    "height": 152,
    "origWidth": 152,
    "origHeight": 152,
    "trim": {
      "x": 23,
      "y": 23,
      "w": 822,
      "h": 822,
      "imgW": 868,
      "imgH": 868
    },
    "ports": {
      "out1": {
        "x": 8,
        "y": 42,
        "label": "OUT1"
      },
      "out2": {
        "x": 8,
        "y": 57,
        "label": "OUT2"
      },
      "out3": {
        "x": 144,
        "y": 42,
        "label": "OUT3"
      },
      "out4": {
        "x": 144,
        "y": 57,
        "label": "OUT4"
      },
      "vms": {
        "x": 16,
        "y": 142,
        "label": "VMS"
      },
      "gnd": {
        "x": 31,
        "y": 142,
        "label": "GND"
      },
      "5v": {
        "x": 46,
        "y": 142,
        "label": "5V"
      },
      "ena": {
        "x": 61,
        "y": 142,
        "label": "ENA"
      },
      "in1": {
        "x": 76,
        "y": 142,
        "label": "IN1"
      },
      "in2": {
        "x": 91,
        "y": 142,
        "label": "IN2"
      },
      "in3": {
        "x": 106,
        "y": 142,
        "label": "IN3"
      },
      "in4": {
        "x": 121,
        "y": 142,
        "label": "IN4"
      },
      "enb": {
        "x": 136,
        "y": 142,
        "label": "ENB"
      }
    }
  },
  "driver.l298n_module": {
    "width": 152,
    "height": 152,
    "origWidth": 152,
    "origHeight": 152,
    "trim": {
      "x": 23,
      "y": 23,
      "w": 822,
      "h": 822,
      "imgW": 868,
      "imgH": 868
    },
    "ports": {
      "out1": {
        "x": 8,
        "y": 42,
        "label": "OUT1"
      },
      "out2": {
        "x": 8,
        "y": 57,
        "label": "OUT2"
      },
      "out3": {
        "x": 144,
        "y": 42,
        "label": "OUT3"
      },
      "out4": {
        "x": 144,
        "y": 57,
        "label": "OUT4"
      },
      "vms": {
        "x": 16,
        "y": 142,
        "label": "VMS"
      },
      "gnd": {
        "x": 31,
        "y": 142,
        "label": "GND"
      },
      "5v": {
        "x": 46,
        "y": 142,
        "label": "5V"
      },
      "ena": {
        "x": 61,
        "y": 142,
        "label": "ENA"
      },
      "in1": {
        "x": 76,
        "y": 142,
        "label": "IN1"
      },
      "in2": {
        "x": 91,
        "y": 142,
        "label": "IN2"
      },
      "in3": {
        "x": 106,
        "y": 142,
        "label": "IN3"
      },
      "in4": {
        "x": 121,
        "y": 142,
        "label": "IN4"
      },
      "enb": {
        "x": 136,
        "y": 142,
        "label": "ENB"
      }
    }
  },
  "ic.4n35": {
    "width": 66,
    "height": 52,
    "origWidth": 66,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "anode": {
        "x": 18,
        "y": 48.5,
        "label": "ANODE",
        "pin": 1,
        "side": "bottom"
      },
      "base": {
        "x": 18,
        "y": 3.5,
        "label": "BASE",
        "pin": 6,
        "side": "top"
      },
      "cathode": {
        "x": 33,
        "y": 48.5,
        "label": "CATHODE",
        "pin": 2,
        "side": "bottom"
      },
      "collector": {
        "x": 33,
        "y": 3.5,
        "label": "COLLECTOR",
        "pin": 5,
        "side": "top"
      },
      "nc": {
        "x": 48,
        "y": 48.5,
        "label": "NC",
        "pin": 3,
        "side": "bottom"
      },
      "emitter": {
        "x": 48,
        "y": 3.5,
        "label": "EMITTER",
        "pin": 4,
        "side": "top"
      }
    }
  },
  "ic.74hc00": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "b4": {
        "x": 27,
        "y": 2.2,
        "label": "B4",
        "pin": 13,
        "side": "top"
      },
      "a4": {
        "x": 42,
        "y": 2.2,
        "label": "A4",
        "pin": 12,
        "side": "top"
      },
      "y4": {
        "x": 56.9,
        "y": 2.2,
        "label": "Y4",
        "pin": 11,
        "side": "top"
      },
      "b3": {
        "x": 71.9,
        "y": 2.2,
        "label": "B3",
        "pin": 10,
        "side": "top"
      },
      "a3": {
        "x": 86.9,
        "y": 2.2,
        "label": "A3",
        "pin": 9,
        "side": "top"
      },
      "y3": {
        "x": 101.9,
        "y": 2.2,
        "label": "Y3",
        "pin": 8,
        "side": "top"
      },
      "a1": {
        "x": 12,
        "y": 52.8,
        "label": "A1",
        "pin": 1,
        "side": "bottom"
      },
      "b1": {
        "x": 27,
        "y": 52.8,
        "label": "B1",
        "pin": 2,
        "side": "bottom"
      },
      "y1": {
        "x": 42,
        "y": 52.8,
        "label": "Y1",
        "pin": 3,
        "side": "bottom"
      },
      "a2": {
        "x": 56.9,
        "y": 52.8,
        "label": "A2",
        "pin": 4,
        "side": "bottom"
      },
      "b2": {
        "x": 71.9,
        "y": 52.8,
        "label": "B2",
        "pin": 5,
        "side": "bottom"
      },
      "y2": {
        "x": 86.9,
        "y": 52.8,
        "label": "Y2",
        "pin": 6,
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      }
    }
  },
  "ic.74hc02": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "y4": {
        "x": 27,
        "y": 2.2,
        "label": "Y4",
        "pin": 13,
        "side": "top"
      },
      "b4": {
        "x": 42,
        "y": 2.2,
        "label": "B4",
        "pin": 12,
        "side": "top"
      },
      "a4": {
        "x": 56.9,
        "y": 2.2,
        "label": "A4",
        "pin": 11,
        "side": "top"
      },
      "y3": {
        "x": 71.9,
        "y": 2.2,
        "label": "Y3",
        "pin": 10,
        "side": "top"
      },
      "b3": {
        "x": 86.9,
        "y": 2.2,
        "label": "B3",
        "pin": 9,
        "side": "top"
      },
      "a3": {
        "x": 101.9,
        "y": 2.2,
        "label": "A3",
        "pin": 8,
        "side": "top"
      },
      "y1": {
        "x": 12,
        "y": 52.8,
        "label": "Y1",
        "pin": 1,
        "side": "bottom"
      },
      "a1": {
        "x": 27,
        "y": 52.8,
        "label": "A1",
        "pin": 2,
        "side": "bottom"
      },
      "b1": {
        "x": 42,
        "y": 52.8,
        "label": "B1",
        "pin": 3,
        "side": "bottom"
      },
      "y2": {
        "x": 56.9,
        "y": 52.8,
        "label": "Y2",
        "pin": 4,
        "side": "bottom"
      },
      "a2": {
        "x": 71.9,
        "y": 52.8,
        "label": "A2",
        "pin": 5,
        "side": "bottom"
      },
      "b2": {
        "x": 86.9,
        "y": 52.8,
        "label": "B2",
        "pin": 6,
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      }
    }
  },
  "ic.74hc04": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "a6": {
        "x": 27,
        "y": 2.2,
        "label": "A6",
        "pin": 13,
        "side": "top"
      },
      "y6": {
        "x": 42,
        "y": 2.2,
        "label": "Y6",
        "pin": 12,
        "side": "top"
      },
      "a5": {
        "x": 56.9,
        "y": 2.2,
        "label": "A5",
        "pin": 11,
        "side": "top"
      },
      "y5": {
        "x": 71.9,
        "y": 2.2,
        "label": "Y5",
        "pin": 10,
        "side": "top"
      },
      "a4": {
        "x": 86.9,
        "y": 2.2,
        "label": "A4",
        "pin": 9,
        "side": "top"
      },
      "y4": {
        "x": 101.9,
        "y": 2.2,
        "label": "Y4",
        "pin": 8,
        "side": "top"
      },
      "a1": {
        "x": 12,
        "y": 52.8,
        "label": "A1",
        "pin": 1,
        "side": "bottom"
      },
      "y1": {
        "x": 27,
        "y": 52.8,
        "label": "Y1",
        "pin": 2,
        "side": "bottom"
      },
      "a2": {
        "x": 42,
        "y": 52.8,
        "label": "A2",
        "pin": 3,
        "side": "bottom"
      },
      "y2": {
        "x": 56.9,
        "y": 52.8,
        "label": "Y2",
        "pin": 4,
        "side": "bottom"
      },
      "a3": {
        "x": 71.9,
        "y": 52.8,
        "label": "A3",
        "pin": 5,
        "side": "bottom"
      },
      "y3": {
        "x": 86.9,
        "y": 52.8,
        "label": "Y3",
        "pin": 6,
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      }
    }
  },
  "ic.74hc08": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "b4": {
        "x": 27,
        "y": 2.2,
        "label": "B4",
        "pin": 13,
        "side": "top"
      },
      "a4": {
        "x": 42,
        "y": 2.2,
        "label": "A4",
        "pin": 12,
        "side": "top"
      },
      "y4": {
        "x": 56.9,
        "y": 2.2,
        "label": "Y4",
        "pin": 11,
        "side": "top"
      },
      "b3": {
        "x": 71.9,
        "y": 2.2,
        "label": "B3",
        "pin": 10,
        "side": "top"
      },
      "a3": {
        "x": 86.9,
        "y": 2.2,
        "label": "A3",
        "pin": 9,
        "side": "top"
      },
      "y3": {
        "x": 101.9,
        "y": 2.2,
        "label": "Y3",
        "pin": 8,
        "side": "top"
      },
      "a1": {
        "x": 12,
        "y": 52.8,
        "label": "A1",
        "pin": 1,
        "side": "bottom"
      },
      "b1": {
        "x": 27,
        "y": 52.8,
        "label": "B1",
        "pin": 2,
        "side": "bottom"
      },
      "y1": {
        "x": 42,
        "y": 52.8,
        "label": "Y1",
        "pin": 3,
        "side": "bottom"
      },
      "a2": {
        "x": 56.9,
        "y": 52.8,
        "label": "A2",
        "pin": 4,
        "side": "bottom"
      },
      "b2": {
        "x": 71.9,
        "y": 52.8,
        "label": "B2",
        "pin": 5,
        "side": "bottom"
      },
      "y2": {
        "x": 86.9,
        "y": 52.8,
        "label": "Y2",
        "pin": 6,
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      }
    }
  },
  "ic.74hc138": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "a": {
        "x": 18,
        "y": 48.5,
        "label": "A",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 16,
        "side": "top"
      },
      "b": {
        "x": 33,
        "y": 48.5,
        "label": "B",
        "pin": 2,
        "side": "bottom"
      },
      "y0": {
        "x": 33,
        "y": 3.5,
        "label": "Y0",
        "pin": 15,
        "side": "top"
      },
      "c": {
        "x": 48,
        "y": 48.5,
        "label": "C",
        "pin": 3,
        "side": "bottom"
      },
      "y1": {
        "x": 48,
        "y": 3.5,
        "label": "Y1",
        "pin": 14,
        "side": "top"
      },
      "g2a": {
        "x": 63,
        "y": 48.5,
        "label": "G2A",
        "pin": 4,
        "side": "bottom"
      },
      "y2": {
        "x": 63,
        "y": 3.5,
        "label": "Y2",
        "pin": 13,
        "side": "top"
      },
      "g2b": {
        "x": 78,
        "y": 48.5,
        "label": "G2B",
        "pin": 5,
        "side": "bottom"
      },
      "y3": {
        "x": 78,
        "y": 3.5,
        "label": "Y3",
        "pin": 12,
        "side": "top"
      },
      "g1": {
        "x": 93,
        "y": 48.5,
        "label": "G1",
        "pin": 6,
        "side": "bottom"
      },
      "y4": {
        "x": 93,
        "y": 3.5,
        "label": "Y4",
        "pin": 11,
        "side": "top"
      },
      "y7": {
        "x": 108,
        "y": 48.5,
        "label": "Y7",
        "pin": 7,
        "side": "bottom"
      },
      "y5": {
        "x": 108,
        "y": 3.5,
        "label": "Y5",
        "pin": 10,
        "side": "top"
      },
      "gnd": {
        "x": 123,
        "y": 48.5,
        "label": "GND",
        "pin": 8,
        "side": "bottom"
      },
      "y6": {
        "x": 123,
        "y": 3.5,
        "label": "Y6",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.74hc32": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "b4": {
        "x": 27,
        "y": 2.2,
        "label": "B4",
        "pin": 13,
        "side": "top"
      },
      "a4": {
        "x": 42,
        "y": 2.2,
        "label": "A4",
        "pin": 12,
        "side": "top"
      },
      "y4": {
        "x": 56.9,
        "y": 2.2,
        "label": "Y4",
        "pin": 11,
        "side": "top"
      },
      "b3": {
        "x": 71.9,
        "y": 2.2,
        "label": "B3",
        "pin": 10,
        "side": "top"
      },
      "a3": {
        "x": 86.9,
        "y": 2.2,
        "label": "A3",
        "pin": 9,
        "side": "top"
      },
      "y3": {
        "x": 101.9,
        "y": 2.2,
        "label": "Y3",
        "pin": 8,
        "side": "top"
      },
      "a1": {
        "x": 12,
        "y": 52.8,
        "label": "A1",
        "pin": 1,
        "side": "bottom"
      },
      "b1": {
        "x": 27,
        "y": 52.8,
        "label": "B1",
        "pin": 2,
        "side": "bottom"
      },
      "y1": {
        "x": 42,
        "y": 52.8,
        "label": "Y1",
        "pin": 3,
        "side": "bottom"
      },
      "a2": {
        "x": 56.9,
        "y": 52.8,
        "label": "A2",
        "pin": 4,
        "side": "bottom"
      },
      "b2": {
        "x": 71.9,
        "y": 52.8,
        "label": "B2",
        "pin": 5,
        "side": "bottom"
      },
      "y2": {
        "x": 86.9,
        "y": 52.8,
        "label": "Y2",
        "pin": 6,
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      }
    }
  },
  "ic.74hc86": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "b4": {
        "x": 27,
        "y": 2.2,
        "label": "B4",
        "pin": 13,
        "side": "top"
      },
      "a4": {
        "x": 42,
        "y": 2.2,
        "label": "A4",
        "pin": 12,
        "side": "top"
      },
      "y4": {
        "x": 56.9,
        "y": 2.2,
        "label": "Y4",
        "pin": 11,
        "side": "top"
      },
      "b3": {
        "x": 71.9,
        "y": 2.2,
        "label": "B3",
        "pin": 10,
        "side": "top"
      },
      "a3": {
        "x": 86.9,
        "y": 2.2,
        "label": "A3",
        "pin": 9,
        "side": "top"
      },
      "y3": {
        "x": 101.9,
        "y": 2.2,
        "label": "Y3",
        "pin": 8,
        "side": "top"
      },
      "a1": {
        "x": 12,
        "y": 52.8,
        "label": "A1",
        "pin": 1,
        "side": "bottom"
      },
      "b1": {
        "x": 27,
        "y": 52.8,
        "label": "B1",
        "pin": 2,
        "side": "bottom"
      },
      "y1": {
        "x": 42,
        "y": 52.8,
        "label": "Y1",
        "pin": 3,
        "side": "bottom"
      },
      "a2": {
        "x": 56.9,
        "y": 52.8,
        "label": "A2",
        "pin": 4,
        "side": "bottom"
      },
      "b2": {
        "x": 71.9,
        "y": 52.8,
        "label": "B2",
        "pin": 5,
        "side": "bottom"
      },
      "y2": {
        "x": 86.9,
        "y": 52.8,
        "label": "Y2",
        "pin": 6,
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      }
    }
  },
  "ic.74ls47": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "b": {
        "x": 18,
        "y": 48.5,
        "label": "B",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 16,
        "side": "top"
      },
      "c": {
        "x": 33,
        "y": 48.5,
        "label": "C",
        "pin": 2,
        "side": "bottom"
      },
      "f_seg": {
        "x": 33,
        "y": 3.5,
        "label": "F_SEG",
        "pin": 15,
        "side": "top"
      },
      "lt": {
        "x": 48,
        "y": 48.5,
        "label": "LT",
        "pin": 3,
        "side": "bottom"
      },
      "g_seg": {
        "x": 48,
        "y": 3.5,
        "label": "G_SEG",
        "pin": 14,
        "side": "top"
      },
      "bi_rbo": {
        "x": 63,
        "y": 48.5,
        "label": "BI_RBO",
        "pin": 4,
        "side": "bottom"
      },
      "a_seg": {
        "x": 63,
        "y": 3.5,
        "label": "A_SEG",
        "pin": 13,
        "side": "top"
      },
      "rbi": {
        "x": 78,
        "y": 48.5,
        "label": "RBI",
        "pin": 5,
        "side": "bottom"
      },
      "b_seg": {
        "x": 78,
        "y": 3.5,
        "label": "B_SEG",
        "pin": 12,
        "side": "top"
      },
      "d": {
        "x": 93,
        "y": 48.5,
        "label": "D",
        "pin": 6,
        "side": "bottom"
      },
      "c_seg": {
        "x": 93,
        "y": 3.5,
        "label": "C_SEG",
        "pin": 11,
        "side": "top"
      },
      "a": {
        "x": 108,
        "y": 48.5,
        "label": "A",
        "pin": 7,
        "side": "bottom"
      },
      "d_seg": {
        "x": 108,
        "y": 3.5,
        "label": "D_SEG",
        "pin": 10,
        "side": "top"
      },
      "gnd": {
        "x": 123,
        "y": 48.5,
        "label": "GND",
        "pin": 8,
        "side": "bottom"
      },
      "e": {
        "x": 123,
        "y": 3.5,
        "label": "E",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.a4988": {
    "width": 96,
    "height": 110,
    "origWidth": 96,
    "origHeight": 110,
    "trim": {
      "x": 154,
      "y": 102,
      "w": 716,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "en": {
        "x": 10.0,
        "y": 7.3,
        "label": "EN",
        "pin": 1,
        "side": "left"
      },
      "vmot": {
        "x": 88.1,
        "y": 7.3,
        "label": "VMOT",
        "pin": 16,
        "side": "right"
      },
      "ms1": {
        "x": 10.0,
        "y": 20.7,
        "label": "MS1",
        "pin": 2,
        "side": "left"
      },
      "gnd_mot": {
        "x": 88.1,
        "y": 20.8,
        "label": "GND_MOT",
        "pin": 15,
        "side": "right"
      },
      "ms2": {
        "x": 10.0,
        "y": 34.4,
        "label": "MS2",
        "pin": 3,
        "side": "left"
      },
      "2b": {
        "x": 88.1,
        "y": 34.2,
        "label": "2B",
        "pin": 14,
        "side": "right"
      },
      "ms3": {
        "x": 10.0,
        "y": 48.0,
        "label": "MS3",
        "pin": 4,
        "side": "left"
      },
      "2a": {
        "x": 88.1,
        "y": 48.0,
        "label": "2A",
        "pin": 13,
        "side": "right"
      },
      "rst": {
        "x": 10.0,
        "y": 61.5,
        "label": "RST",
        "pin": 5,
        "side": "left"
      },
      "1a": {
        "x": 88.1,
        "y": 61.3,
        "label": "1A",
        "pin": 12,
        "side": "right"
      },
      "slp": {
        "x": 10.0,
        "y": 75.2,
        "label": "SLP",
        "pin": 6,
        "side": "left"
      },
      "1b": {
        "x": 88.1,
        "y": 74.9,
        "label": "1B",
        "pin": 11,
        "side": "right"
      },
      "step": {
        "x": 10.0,
        "y": 88.4,
        "label": "STEP",
        "pin": 7,
        "side": "left"
      },
      "vdd": {
        "x": 88.1,
        "y": 88.6,
        "label": "VDD",
        "pin": 10,
        "side": "right"
      },
      "dir": {
        "x": 10.0,
        "y": 102.3,
        "label": "DIR",
        "pin": 8,
        "side": "left"
      },
      "gnd_log": {
        "x": 88.1,
        "y": 102.3,
        "label": "GND_LOG",
        "pin": 9,
        "side": "right"
      }
    }
  },
  "ic.adc": {
    "width": 112,
    "height": 72,
    "origWidth": 112,
    "origHeight": 72,
    "trim": {
      "x": 2,
      "y": 183,
      "w": 1020,
      "h": 658,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vdd": {
        "x": 12.8,
        "y": 5.4,
        "label": "VDD",
        "role": "power",
        "side": "top"
      },
      "gnd": {
        "x": 23,
        "y": 5.4,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "clk": {
        "x": 33.1,
        "y": 5.4,
        "label": "SCL",
        "role": "clock",
        "side": "top"
      },
      "dout": {
        "x": 43.3,
        "y": 5.4,
        "label": "SDA",
        "role": "digital",
        "side": "top"
      },
      "addr": {
        "x": 53.4,
        "y": 5.4,
        "label": "ADDR",
        "role": "input",
        "side": "top"
      },
      "alrt": {
        "x": 63.5,
        "y": 5.4,
        "label": "ALRT",
        "role": "output",
        "side": "top"
      },
      "vin": {
        "x": 33.2,
        "y": 65.5,
        "label": "A0",
        "role": "analog",
        "side": "bottom"
      },
      "a1": {
        "x": 43.3,
        "y": 65.5,
        "label": "A1",
        "role": "analog",
        "side": "bottom"
      },
      "a2": {
        "x": 53.5,
        "y": 65.5,
        "label": "A2",
        "role": "analog",
        "side": "bottom"
      },
      "a3": {
        "x": 63.6,
        "y": 65.5,
        "label": "A3",
        "role": "analog",
        "side": "bottom"
      }
    }
  },
  "ic.ams1117_3v3": {
    "width": 96,
    "height": 104,
    "origWidth": 96,
    "origHeight": 104,
    "trim": null,
    "ports": {
      "gnd": {
        "x": 33,
        "y": 100.5,
        "label": "GND"
      },
      "vout": {
        "x": 48,
        "y": 100.5,
        "label": "VOUT"
      },
      "vin": {
        "x": 63,
        "y": 100.5,
        "label": "VIN"
      }
    }
  },
  "ic.at24c256": {
    "width": 81,
    "height": 52,
    "origWidth": 81,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "a0": {
        "x": 18,
        "y": 48.5,
        "label": "A0",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "a1": {
        "x": 33,
        "y": 48.5,
        "label": "A1",
        "pin": 2,
        "side": "bottom"
      },
      "wp": {
        "x": 33,
        "y": 3.5,
        "label": "WP",
        "pin": 7,
        "side": "top"
      },
      "a2": {
        "x": 48,
        "y": 48.5,
        "label": "A2",
        "pin": 3,
        "side": "bottom"
      },
      "scl": {
        "x": 48,
        "y": 3.5,
        "label": "SCL",
        "pin": 6,
        "side": "top"
      },
      "gnd": {
        "x": 63,
        "y": 48.5,
        "label": "GND",
        "pin": 4,
        "side": "bottom"
      },
      "sda": {
        "x": 63,
        "y": 3.5,
        "label": "SDA",
        "pin": 5,
        "side": "top"
      }
    }
  },
  "ic.cd4017": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "q5": {
        "x": 18,
        "y": 48.5,
        "label": "Q5",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 16,
        "side": "top"
      },
      "q1": {
        "x": 33,
        "y": 48.5,
        "label": "Q1",
        "pin": 2,
        "side": "bottom"
      },
      "rst": {
        "x": 33,
        "y": 3.5,
        "label": "RST",
        "pin": 15,
        "side": "top"
      },
      "q0": {
        "x": 48,
        "y": 48.5,
        "label": "Q0",
        "pin": 3,
        "side": "bottom"
      },
      "clk": {
        "x": 48,
        "y": 3.5,
        "label": "CLK",
        "pin": 14,
        "side": "top"
      },
      "q2": {
        "x": 63,
        "y": 48.5,
        "label": "Q2",
        "pin": 4,
        "side": "bottom"
      },
      "en": {
        "x": 63,
        "y": 3.5,
        "label": "EN",
        "pin": 13,
        "side": "top"
      },
      "q6": {
        "x": 78,
        "y": 48.5,
        "label": "Q6",
        "pin": 5,
        "side": "bottom"
      },
      "co": {
        "x": 78,
        "y": 3.5,
        "label": "CO",
        "pin": 12,
        "side": "top"
      },
      "q7": {
        "x": 93,
        "y": 48.5,
        "label": "Q7",
        "pin": 6,
        "side": "bottom"
      },
      "q9": {
        "x": 93,
        "y": 3.5,
        "label": "Q9",
        "pin": 11,
        "side": "top"
      },
      "q3": {
        "x": 108,
        "y": 48.5,
        "label": "Q3",
        "pin": 7,
        "side": "bottom"
      },
      "q4": {
        "x": 108,
        "y": 3.5,
        "label": "Q4",
        "pin": 10,
        "side": "top"
      },
      "gnd": {
        "x": 123,
        "y": 48.5,
        "label": "GND",
        "pin": 8,
        "side": "bottom"
      },
      "q8": {
        "x": 123,
        "y": 3.5,
        "label": "Q8",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.cd4051": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "ch4": {
        "x": 18,
        "y": 48.5,
        "label": "CH4",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 16,
        "side": "top"
      },
      "ch6": {
        "x": 33,
        "y": 48.5,
        "label": "CH6",
        "pin": 2,
        "side": "bottom"
      },
      "ch2": {
        "x": 33,
        "y": 3.5,
        "label": "CH2",
        "pin": 15,
        "side": "top"
      },
      "com": {
        "x": 48,
        "y": 48.5,
        "label": "COM",
        "pin": 3,
        "side": "bottom"
      },
      "ch1": {
        "x": 48,
        "y": 3.5,
        "label": "CH1",
        "pin": 14,
        "side": "top"
      },
      "ch7": {
        "x": 63,
        "y": 48.5,
        "label": "CH7",
        "pin": 4,
        "side": "bottom"
      },
      "ch0": {
        "x": 63,
        "y": 3.5,
        "label": "CH0",
        "pin": 13,
        "side": "top"
      },
      "ch5": {
        "x": 78,
        "y": 48.5,
        "label": "CH5",
        "pin": 5,
        "side": "bottom"
      },
      "ch3": {
        "x": 78,
        "y": 3.5,
        "label": "CH3",
        "pin": 12,
        "side": "top"
      },
      "inh": {
        "x": 93,
        "y": 48.5,
        "label": "INH",
        "pin": 6,
        "side": "bottom"
      },
      "a": {
        "x": 93,
        "y": 3.5,
        "label": "A",
        "pin": 11,
        "side": "top"
      },
      "vee": {
        "x": 108,
        "y": 48.5,
        "label": "VEE",
        "pin": 7,
        "side": "bottom"
      },
      "b": {
        "x": 108,
        "y": 3.5,
        "label": "B",
        "pin": 10,
        "side": "top"
      },
      "gnd": {
        "x": 123,
        "y": 48.5,
        "label": "GND",
        "pin": 8,
        "side": "bottom"
      },
      "c": {
        "x": 123,
        "y": 3.5,
        "label": "C",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.d_flipflop": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "role": "power",
        "side": "top"
      },
      "clr2": {
        "x": 27,
        "y": 2.2,
        "label": "2CLR",
        "role": "control",
        "side": "top"
      },
      "d2": {
        "x": 42,
        "y": 2.2,
        "label": "2D",
        "role": "input",
        "side": "top"
      },
      "clk2": {
        "x": 56.9,
        "y": 2.2,
        "label": "2CLK",
        "role": "clock",
        "side": "top"
      },
      "pre2": {
        "x": 71.9,
        "y": 2.2,
        "label": "2PRE",
        "role": "control",
        "side": "top"
      },
      "q2": {
        "x": 86.9,
        "y": 2.2,
        "label": "2Q",
        "role": "output",
        "side": "top"
      },
      "q2_bar": {
        "x": 101.9,
        "y": 2.2,
        "label": "2Q_BAR",
        "role": "output",
        "side": "top"
      },
      "clr1": {
        "x": 12,
        "y": 52.8,
        "label": "1CLR",
        "role": "control",
        "side": "bottom"
      },
      "d": {
        "x": 27,
        "y": 52.8,
        "label": "1D",
        "role": "input",
        "side": "bottom"
      },
      "clk": {
        "x": 42,
        "y": 52.8,
        "label": "1CLK",
        "role": "clock",
        "side": "bottom"
      },
      "pre1": {
        "x": 56.9,
        "y": 52.8,
        "label": "1PRE",
        "role": "control",
        "side": "bottom"
      },
      "q": {
        "x": 71.9,
        "y": 52.8,
        "label": "1Q",
        "role": "output",
        "side": "bottom"
      },
      "q_bar": {
        "x": 86.9,
        "y": 52.8,
        "label": "1Q_BAR",
        "role": "output",
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "ic.dac": {
    "width": 98,
    "height": 85,
    "origWidth": 98,
    "origHeight": 85,
    "trim": {
      "x": 2,
      "y": 69,
      "w": 1020,
      "h": 886,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a0": {
        "x": 35.6,
        "y": 6.8,
        "label": "A0",
        "role": "digital",
        "side": "top"
      },
      "vout": {
        "x": 48.7,
        "y": 6.8,
        "label": "OUT",
        "role": "analog",
        "side": "top"
      },
      "gnd2": {
        "x": 61.7,
        "y": 6.8,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "vcc": {
        "x": 22.7,
        "y": 77.4,
        "label": "VCC",
        "role": "power",
        "side": "bottom"
      },
      "scl": {
        "x": 35.8,
        "y": 77.4,
        "label": "SCL",
        "role": "digital",
        "side": "bottom"
      },
      "sda": {
        "x": 48.9,
        "y": 77.4,
        "label": "SDA",
        "role": "digital",
        "side": "bottom"
      },
      "gnd": {
        "x": 61.9,
        "y": 77.4,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "ic.dip8": {
    "width": 55,
    "height": 55,
    "origWidth": 76,
    "origHeight": 76,
    "trim": {
      "x": 101,
      "y": 101,
      "w": 822,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "p8": {
        "x": 4.9,
        "y": 2.8,
        "label": "P8",
        "pin": 8,
        "side": "top"
      },
      "p7": {
        "x": 19.9,
        "y": 2.8,
        "label": "P7",
        "pin": 7,
        "side": "top"
      },
      "p6": {
        "x": 35,
        "y": 2.8,
        "label": "P6",
        "pin": 6,
        "side": "top"
      },
      "p5": {
        "x": 50,
        "y": 2.8,
        "label": "P5",
        "pin": 5,
        "side": "top"
      },
      "p1": {
        "x": 4.9,
        "y": 52.3,
        "label": "P1",
        "pin": 1,
        "side": "bottom"
      },
      "p2": {
        "x": 19.9,
        "y": 52.3,
        "label": "P2",
        "pin": 2,
        "side": "bottom"
      },
      "p3": {
        "x": 35,
        "y": 52.3,
        "label": "P3",
        "pin": 3,
        "side": "bottom"
      },
      "p4": {
        "x": 50,
        "y": 52.3,
        "label": "P4",
        "pin": 4,
        "side": "bottom"
      }
    }
  },
  "ic.ds1307": {
    "width": 81,
    "height": 52,
    "origWidth": 81,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "x1": {
        "x": 18,
        "y": 48.5,
        "label": "X1",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "x2": {
        "x": 33,
        "y": 48.5,
        "label": "X2",
        "pin": 2,
        "side": "bottom"
      },
      "sqw": {
        "x": 33,
        "y": 3.5,
        "label": "SQW",
        "pin": 7,
        "side": "top"
      },
      "vbat": {
        "x": 48,
        "y": 48.5,
        "label": "VBAT",
        "pin": 3,
        "side": "bottom"
      },
      "scl": {
        "x": 48,
        "y": 3.5,
        "label": "SCL",
        "pin": 6,
        "side": "top"
      },
      "gnd": {
        "x": 63,
        "y": 48.5,
        "label": "GND",
        "pin": 4,
        "side": "bottom"
      },
      "sda": {
        "x": 63,
        "y": 3.5,
        "label": "SDA",
        "pin": 5,
        "side": "top"
      }
    }
  },
  "ic.l293d": {
    "width": 141,
    "height": 68,
    "origWidth": 141,
    "origHeight": 68,
    "trim": {
      "x": 102,
      "y": 315,
      "w": 820,
      "h": 394,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "en1": {
        "x": 5.6,
        "y": 66.8,
        "label": "EN1",
        "pin": 1,
        "side": "bottom"
      },
      "vcc1": {
        "x": 5.6,
        "y": 1.0,
        "label": "VCC1",
        "pin": 16,
        "side": "top"
      },
      "in1": {
        "x": 24.0,
        "y": 66.8,
        "label": "IN1",
        "pin": 2,
        "side": "bottom"
      },
      "in4": {
        "x": 24.0,
        "y": 1.0,
        "label": "IN4",
        "pin": 15,
        "side": "top"
      },
      "out1": {
        "x": 42.6,
        "y": 66.8,
        "label": "OUT1",
        "pin": 3,
        "side": "bottom"
      },
      "out4": {
        "x": 42.6,
        "y": 1.0,
        "label": "OUT4",
        "pin": 14,
        "side": "top"
      },
      "gnd1": {
        "x": 61.1,
        "y": 66.8,
        "label": "GND1",
        "pin": 4,
        "side": "bottom"
      },
      "gnd4": {
        "x": 61.1,
        "y": 1.0,
        "label": "GND4",
        "pin": 13,
        "side": "top"
      },
      "gnd2": {
        "x": 79.7,
        "y": 66.8,
        "label": "GND2",
        "pin": 5,
        "side": "bottom"
      },
      "gnd3": {
        "x": 79.7,
        "y": 1.0,
        "label": "GND3",
        "pin": 12,
        "side": "top"
      },
      "out2": {
        "x": 98.3,
        "y": 66.8,
        "label": "OUT2",
        "pin": 6,
        "side": "bottom"
      },
      "out3": {
        "x": 98.3,
        "y": 1.0,
        "label": "OUT3",
        "pin": 11,
        "side": "top"
      },
      "in2": {
        "x": 116.8,
        "y": 66.8,
        "label": "IN2",
        "pin": 7,
        "side": "bottom"
      },
      "in3": {
        "x": 116.8,
        "y": 1.0,
        "label": "IN3",
        "pin": 10,
        "side": "top"
      },
      "vcc2": {
        "x": 135.2,
        "y": 66.8,
        "label": "VCC2",
        "pin": 8,
        "side": "bottom"
      },
      "en2": {
        "x": 135.2,
        "y": 1.0,
        "label": "EN2",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "robotics.wheel": {
    "width": 96,
    "height": 96,
    "origWidth": 96,
    "origHeight": 96,
    "trim": {
      "x": 102,
      "y": 102,
      "w": 820,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "hub": {
        "x": 48.0,
        "y": 48.0,
        "label": "HUB",
        "side": "top"
      }
    }
  },
  "actuator.bldc_motor": {
    "width": 77,
    "height": 138,
    "origWidth": 77,
    "origHeight": 138,
    "trim": {
      "x": 284,
      "y": 102,
      "w": 456,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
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
  },
  "display.tft_st7735": {
    "width": 96,
    "height": 161,
    "origWidth": 96,
    "origHeight": 161,
    "trim": {
      "x": 268,
      "y": 102,
      "w": 488,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 23.2,
        "y": 155.4,
        "label": "GND",
        "side": "bottom"
      },
      "vcc": {
        "x": 30.2,
        "y": 155.3,
        "label": "VCC",
        "side": "bottom"
      },
      "scl": {
        "x": 37.3,
        "y": 155.4,
        "label": "SCL",
        "side": "bottom"
      },
      "sda": {
        "x": 44.3,
        "y": 155.4,
        "label": "SDA",
        "side": "bottom"
      },
      "res": {
        "x": 51.4,
        "y": 155.4,
        "label": "RES",
        "side": "bottom"
      },
      "dc": {
        "x": 58.5,
        "y": 155.4,
        "label": "DC",
        "side": "bottom"
      },
      "cs": {
        "x": 65.6,
        "y": 155.2,
        "label": "CS",
        "side": "bottom"
      },
      "blk": {
        "x": 72.6,
        "y": 155.4,
        "label": "BLK",
        "side": "bottom"
      }
    }
  },
  "mcu.esp32_c3_supermini": {
    "width": 136,
    "height": 103,
    "origWidth": 136,
    "origHeight": 103,
    "trim": {
      "x": 102,
      "y": 202,
      "w": 820,
      "h": 620,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "5v": {
        "x": 23.8,
        "y": 6.7,
        "label": "5V",
        "side": "top"
      },
      "gnd": {
        "x": 38.4,
        "y": 6.7,
        "label": "GND",
        "side": "top"
      },
      "3v3": {
        "x": 52.8,
        "y": 6.7,
        "label": "3V3",
        "side": "top"
      },
      "gpio4": {
        "x": 67.3,
        "y": 6.7,
        "label": "GP4",
        "side": "top"
      },
      "gpio3": {
        "x": 81.8,
        "y": 6.7,
        "label": "GP3",
        "side": "top"
      },
      "gpio2": {
        "x": 96.4,
        "y": 6.7,
        "label": "GP2",
        "side": "top"
      },
      "gpio1": {
        "x": 110.8,
        "y": 6.7,
        "label": "GP1",
        "side": "top"
      },
      "gpio0": {
        "x": 125.5,
        "y": 6.7,
        "label": "GP0",
        "side": "top"
      },
      "gpio5": {
        "x": 23.9,
        "y": 95.1,
        "label": "GP5",
        "side": "bottom"
      },
      "gpio6": {
        "x": 38.3,
        "y": 95.1,
        "label": "GP6",
        "side": "bottom"
      },
      "gpio7": {
        "x": 52.9,
        "y": 95.1,
        "label": "GP7",
        "side": "bottom"
      },
      "gpio8": {
        "x": 67.3,
        "y": 95.1,
        "label": "GP8",
        "side": "bottom"
      },
      "gpio9": {
        "x": 81.8,
        "y": 95.1,
        "label": "GP9",
        "side": "bottom"
      },
      "gpio10": {
        "x": 96.4,
        "y": 95.1,
        "label": "GP10",
        "side": "bottom"
      },
      "gpio20": {
        "x": 111.0,
        "y": 95.1,
        "label": "RX/20",
        "side": "bottom"
      },
      "gpio21": {
        "x": 125.4,
        "y": 95.1,
        "label": "TX/21",
        "side": "bottom"
      }
    }
  },
  "sensor.pi_camera": {
    "width": 49,
    "height": 132,
    "origWidth": 49,
    "origHeight": 132,
    "trim": {
      "x": 361,
      "y": 102,
      "w": 302,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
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
  },
  "power.lm2596_buck": {
    "width": 156,
    "height": 78,
    "origWidth": 156,
    "origHeight": 78,
    "trim": {
      "x": 102,
      "y": 307,
      "w": 820,
      "h": 410,
      "imgW": 1024,
      "imgH": 1024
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
  },
  "source.lipo_3s": {
    "width": 176,
    "height": 49,
    "origWidth": 176,
    "origHeight": 49,
    "trim": {
      "x": 102,
      "y": 397,
      "w": 820,
      "h": 230,
      "imgW": 1024,
      "imgH": 1024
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
  },
  "sensor.gy271_compass": {
    "width": 104,
    "height": 97,
    "origWidth": 104,
    "origHeight": 97,
    "trim": {
      "x": 102,
      "y": 129,
      "w": 820,
      "h": 766,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 16.7,
        "y": 85.9,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 34.3,
        "y": 85.9,
        "label": "GND",
        "side": "bottom"
      },
      "scl": {
        "x": 51.9,
        "y": 85.9,
        "label": "SCL",
        "side": "bottom"
      },
      "sda": {
        "x": 69.5,
        "y": 85.9,
        "label": "SDA",
        "side": "bottom"
      },
      "drdy": {
        "x": 87.1,
        "y": 85.9,
        "label": "DRDY",
        "side": "bottom"
      }
    }
  },
  "sensor.vl53l0x": {
    "width": 132,
    "height": 71,
    "origWidth": 132,
    "origHeight": 71,
    "trim": {
      "x": 102,
      "y": 291,
      "w": 820,
      "h": 442,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 33.7,
        "y": 62.3,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 46.6,
        "y": 62.3,
        "label": "GND",
        "side": "bottom"
      },
      "scl": {
        "x": 59.5,
        "y": 62.3,
        "label": "SCL",
        "side": "bottom"
      },
      "sda": {
        "x": 72.4,
        "y": 62.3,
        "label": "SDA",
        "side": "bottom"
      },
      "gpio1": {
        "x": 85.2,
        "y": 62.3,
        "label": "GPIO1",
        "side": "bottom"
      },
      "xshut": {
        "x": 98.1,
        "y": 62.3,
        "label": "XSHUT",
        "side": "bottom"
      }
    }
  },
  "driver.tb6612fng": {
    "width": 104,
    "height": 121,
    "origWidth": 104,
    "origHeight": 121,
    "trim": {
      "x": 161,
      "y": 102,
      "w": 702,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vm": {
        "x": 9.5,
        "y": 16.2,
        "label": "VM",
        "side": "left"
      },
      "vcc": {
        "x": 9.5,
        "y": 29.1,
        "label": "VCC",
        "side": "left"
      },
      "gnd": {
        "x": 9.5,
        "y": 41.5,
        "label": "GND",
        "side": "left"
      },
      "ao1": {
        "x": 9.5,
        "y": 53.8,
        "label": "AO1",
        "side": "left"
      },
      "ao2": {
        "x": 9.5,
        "y": 66.6,
        "label": "AO2",
        "side": "left"
      },
      "bo2": {
        "x": 9.5,
        "y": 79.2,
        "label": "BO2",
        "side": "left"
      },
      "bo1": {
        "x": 9.5,
        "y": 91.2,
        "label": "BO1",
        "side": "left"
      },
      "gnd2": {
        "x": 9.5,
        "y": 104.1,
        "label": "GND",
        "side": "left"
      },
      "pwma": {
        "x": 94.3,
        "y": 16.5,
        "label": "PWMA",
        "side": "right"
      },
      "ain2": {
        "x": 94.3,
        "y": 29.0,
        "label": "AIN2",
        "side": "right"
      },
      "ain1": {
        "x": 94.3,
        "y": 41.5,
        "label": "AIN1",
        "side": "right"
      },
      "stby": {
        "x": 94.3,
        "y": 53.6,
        "label": "STBY",
        "side": "right"
      },
      "bin1": {
        "x": 94.3,
        "y": 66.2,
        "label": "BIN1",
        "side": "right"
      },
      "bin2": {
        "x": 94.3,
        "y": 78.7,
        "label": "BIN2",
        "side": "right"
      },
      "pwmb": {
        "x": 94.3,
        "y": 91.6,
        "label": "PWMB",
        "side": "right"
      },
      "gnd3": {
        "x": 94.3,
        "y": 103.7,
        "label": "GND",
        "side": "right"
      }
    }
  },
  "source.battery_18650": {
    "width": 156,
    "height": 41,
    "origWidth": 156,
    "origHeight": 41,
    "trim": {
      "x": 102,
      "y": 403,
      "w": 820,
      "h": 218,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "negative": {
        "x": 2.3,
        "y": 20.5,
        "label": "NEG (-)",
        "side": "left"
      },
      "positive": {
        "x": 154.1,
        "y": 20.5,
        "label": "POS (+)",
        "side": "right"
      }
    }
  },
  "passive.slide_potentiometer": {
    "width": 180,
    "height": 28,
    "origWidth": 180,
    "origHeight": 28,
    "trim": {
      "x": 102,
      "y": 452,
      "w": 820,
      "h": 120,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 1.8,
        "y": 3.4,
        "label": "A (1)",
        "side": "left"
      },
      "2": {
        "x": 1.8,
        "y": 13.9,
        "label": "WIPER (2)",
        "side": "left"
      },
      "3": {
        "x": 1.8,
        "y": 24.4,
        "label": "B (3)",
        "side": "left"
      }
    }
  },
  "switch.rocker": {
    "width": 78,
    "height": 86,
    "origWidth": 78,
    "origHeight": 86,
    "trim": {
      "x": 138,
      "y": 102,
      "w": 748,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 20.3,
        "y": 84.8,
        "label": "A",
        "side": "bottom"
      },
      "b": {
        "x": 57.6,
        "y": 84.8,
        "label": "B",
        "side": "bottom"
      }
    }
  },
  "switch.limit": {
    "width": 112,
    "height": 62,
    "origWidth": 112,
    "origHeight": 62,
    "trim": {
      "x": 102,
      "y": 285,
      "w": 820,
      "h": 454,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "com": {
        "x": 10.8,
        "y": 60.5,
        "label": "COM",
        "side": "bottom"
      },
      "no": {
        "x": 27.0,
        "y": 60.5,
        "label": "NO",
        "side": "bottom"
      },
      "nc": {
        "x": 43.3,
        "y": 60.5,
        "label": "NC",
        "side": "bottom"
      }
    }
  },
  "sensor.ttp223": {
    "width": 69,
    "height": 96,
    "origWidth": 69,
    "origHeight": 96,
    "trim": {
      "x": 217,
      "y": 102,
      "w": 590,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 24.7,
        "y": 89.0,
        "label": "GND",
        "side": "bottom"
      },
      "out": {
        "x": 34.4,
        "y": 89.0,
        "label": "I/O",
        "side": "bottom"
      },
      "vcc": {
        "x": 44.1,
        "y": 89.0,
        "label": "VCC",
        "side": "bottom"
      }
    }
  },
  "ic.l298n": {
    "width": 152,
    "height": 152,
    "origWidth": 152,
    "origHeight": 152,
    "trim": {
      "x": 23,
      "y": 23,
      "w": 822,
      "h": 822,
      "imgW": 868,
      "imgH": 868
    },
    "ports": {
      "out1": {
        "x": 8,
        "y": 42,
        "label": "OUT1"
      },
      "out2": {
        "x": 8,
        "y": 57,
        "label": "OUT2"
      },
      "out3": {
        "x": 144,
        "y": 42,
        "label": "OUT3"
      },
      "out4": {
        "x": 144,
        "y": 57,
        "label": "OUT4"
      },
      "vms": {
        "x": 16,
        "y": 142,
        "label": "VMS"
      },
      "gnd": {
        "x": 31,
        "y": 142,
        "label": "GND"
      },
      "5v": {
        "x": 46,
        "y": 142,
        "label": "5V"
      },
      "ena": {
        "x": 61,
        "y": 142,
        "label": "ENA"
      },
      "in1": {
        "x": 76,
        "y": 142,
        "label": "IN1"
      },
      "in2": {
        "x": 91,
        "y": 142,
        "label": "IN2"
      },
      "in3": {
        "x": 106,
        "y": 142,
        "label": "IN3"
      },
      "in4": {
        "x": 121,
        "y": 142,
        "label": "IN4"
      },
      "enb": {
        "x": 136,
        "y": 142,
        "label": "ENB"
      }
    }
  },
  "ic.lm358": {
    "width": 81,
    "height": 52,
    "origWidth": 81,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "out1": {
        "x": 18,
        "y": 48.5,
        "label": "OUT1",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "in1_neg": {
        "x": 33,
        "y": 48.5,
        "label": "IN1_NEG",
        "pin": 2,
        "side": "bottom"
      },
      "out2": {
        "x": 33,
        "y": 3.5,
        "label": "OUT2",
        "pin": 7,
        "side": "top"
      },
      "in1_pos": {
        "x": 48,
        "y": 48.5,
        "label": "IN1_POS",
        "pin": 3,
        "side": "bottom"
      },
      "in2_neg": {
        "x": 48,
        "y": 3.5,
        "label": "IN2_NEG",
        "pin": 6,
        "side": "top"
      },
      "gnd": {
        "x": 63,
        "y": 48.5,
        "label": "GND",
        "pin": 4,
        "side": "bottom"
      },
      "in2_pos": {
        "x": 63,
        "y": 3.5,
        "label": "IN2_POS",
        "pin": 5,
        "side": "top"
      }
    }
  },
  "ic.lm393": {
    "width": 81,
    "height": 52,
    "origWidth": 81,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "out1": {
        "x": 18,
        "y": 48.5,
        "label": "OUT1",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "in1_neg": {
        "x": 33,
        "y": 48.5,
        "label": "IN1_NEG",
        "pin": 2,
        "side": "bottom"
      },
      "out2": {
        "x": 33,
        "y": 3.5,
        "label": "OUT2",
        "pin": 7,
        "side": "top"
      },
      "in1_pos": {
        "x": 48,
        "y": 48.5,
        "label": "IN1_POS",
        "pin": 3,
        "side": "bottom"
      },
      "in2_neg": {
        "x": 48,
        "y": 3.5,
        "label": "IN2_NEG",
        "pin": 6,
        "side": "top"
      },
      "gnd": {
        "x": 63,
        "y": 48.5,
        "label": "GND",
        "pin": 4,
        "side": "bottom"
      },
      "in2_pos": {
        "x": 63,
        "y": 3.5,
        "label": "IN2_POS",
        "pin": 5,
        "side": "top"
      }
    }
  },
  "ic.lm741": {
    "width": 81,
    "height": 52,
    "origWidth": 81,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "offset_n1": {
        "x": 18,
        "y": 48.5,
        "label": "OFFSET_N1",
        "pin": 1,
        "side": "bottom"
      },
      "nc": {
        "x": 18,
        "y": 3.5,
        "label": "NC",
        "pin": 8,
        "side": "top"
      },
      "in_neg": {
        "x": 33,
        "y": 48.5,
        "label": "IN_NEG",
        "pin": 2,
        "side": "bottom"
      },
      "v_pos": {
        "x": 33,
        "y": 3.5,
        "label": "V_POS",
        "pin": 7,
        "side": "top"
      },
      "in_pos": {
        "x": 48,
        "y": 48.5,
        "label": "IN_POS",
        "pin": 3,
        "side": "bottom"
      },
      "out": {
        "x": 48,
        "y": 3.5,
        "label": "OUT",
        "pin": 6,
        "side": "top"
      },
      "v_neg": {
        "x": 63,
        "y": 48.5,
        "label": "V_NEG",
        "pin": 4,
        "side": "bottom"
      },
      "offset_n2": {
        "x": 63,
        "y": 3.5,
        "label": "OFFSET_N2",
        "pin": 5,
        "side": "top"
      }
    }
  },
  "ic.max232": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "c1_pos": {
        "x": 18,
        "y": 48.5,
        "label": "C1_POS",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 16,
        "side": "top"
      },
      "v_pos": {
        "x": 33,
        "y": 48.5,
        "label": "V_POS",
        "pin": 2,
        "side": "bottom"
      },
      "gnd": {
        "x": 33,
        "y": 3.5,
        "label": "GND",
        "pin": 15,
        "side": "top"
      },
      "c1_neg": {
        "x": 48,
        "y": 48.5,
        "label": "C1_NEG",
        "pin": 3,
        "side": "bottom"
      },
      "t1out": {
        "x": 48,
        "y": 3.5,
        "label": "T1OUT",
        "pin": 14,
        "side": "top"
      },
      "c2_pos": {
        "x": 63,
        "y": 48.5,
        "label": "C2_POS",
        "pin": 4,
        "side": "bottom"
      },
      "r1in": {
        "x": 63,
        "y": 3.5,
        "label": "R1IN",
        "pin": 13,
        "side": "top"
      },
      "c2_neg": {
        "x": 78,
        "y": 48.5,
        "label": "C2_NEG",
        "pin": 5,
        "side": "bottom"
      },
      "r1out": {
        "x": 78,
        "y": 3.5,
        "label": "R1OUT",
        "pin": 12,
        "side": "top"
      },
      "v_neg": {
        "x": 93,
        "y": 48.5,
        "label": "V_NEG",
        "pin": 6,
        "side": "bottom"
      },
      "t1in": {
        "x": 93,
        "y": 3.5,
        "label": "T1IN",
        "pin": 11,
        "side": "top"
      },
      "t2out": {
        "x": 108,
        "y": 48.5,
        "label": "T2OUT",
        "pin": 7,
        "side": "bottom"
      },
      "t2in": {
        "x": 108,
        "y": 3.5,
        "label": "T2IN",
        "pin": 10,
        "side": "top"
      },
      "r2in": {
        "x": 123,
        "y": 48.5,
        "label": "R2IN",
        "pin": 8,
        "side": "bottom"
      },
      "r2out": {
        "x": 123,
        "y": 3.5,
        "label": "R2OUT",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.mcp3008": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "ch0": {
        "x": 18,
        "y": 48.5,
        "label": "CH0",
        "pin": 1,
        "side": "bottom"
      },
      "vdd": {
        "x": 18,
        "y": 3.5,
        "label": "VDD",
        "pin": 16,
        "side": "top"
      },
      "ch1": {
        "x": 33,
        "y": 48.5,
        "label": "CH1",
        "pin": 2,
        "side": "bottom"
      },
      "vref": {
        "x": 33,
        "y": 3.5,
        "label": "VREF",
        "pin": 15,
        "side": "top"
      },
      "ch2": {
        "x": 48,
        "y": 48.5,
        "label": "CH2",
        "pin": 3,
        "side": "bottom"
      },
      "agnd": {
        "x": 48,
        "y": 3.5,
        "label": "AGND",
        "pin": 14,
        "side": "top"
      },
      "ch3": {
        "x": 63,
        "y": 48.5,
        "label": "CH3",
        "pin": 4,
        "side": "bottom"
      },
      "clk": {
        "x": 63,
        "y": 3.5,
        "label": "CLK",
        "pin": 13,
        "side": "top"
      },
      "ch4": {
        "x": 78,
        "y": 48.5,
        "label": "CH4",
        "pin": 5,
        "side": "bottom"
      },
      "dout": {
        "x": 78,
        "y": 3.5,
        "label": "DOUT",
        "pin": 12,
        "side": "top"
      },
      "ch5": {
        "x": 93,
        "y": 48.5,
        "label": "CH5",
        "pin": 6,
        "side": "bottom"
      },
      "din": {
        "x": 93,
        "y": 3.5,
        "label": "DIN",
        "pin": 11,
        "side": "top"
      },
      "ch6": {
        "x": 108,
        "y": 48.5,
        "label": "CH6",
        "pin": 7,
        "side": "bottom"
      },
      "cs": {
        "x": 108,
        "y": 3.5,
        "label": "CS",
        "pin": 10,
        "side": "top"
      },
      "ch7": {
        "x": 123,
        "y": 48.5,
        "label": "CH7",
        "pin": 8,
        "side": "bottom"
      },
      "dgnd": {
        "x": 123,
        "y": 3.5,
        "label": "DGND",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.ne555": {
    "width": 55,
    "height": 55,
    "origWidth": 76,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 3,
      "w": 1020,
      "h": 1018,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 4.9,
        "y": 2.8,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "disch": {
        "x": 20,
        "y": 2.8,
        "label": "DISCH",
        "pin": 7,
        "side": "top"
      },
      "thresh": {
        "x": 35,
        "y": 2.8,
        "label": "THRESH",
        "pin": 6,
        "side": "top"
      },
      "ctrl": {
        "x": 50,
        "y": 2.8,
        "label": "CTRL",
        "pin": 5,
        "side": "top"
      },
      "gnd": {
        "x": 4.9,
        "y": 52.3,
        "label": "GND",
        "pin": 1,
        "side": "bottom"
      },
      "trig": {
        "x": 20,
        "y": 52.3,
        "label": "TRIG",
        "pin": 2,
        "side": "bottom"
      },
      "out": {
        "x": 35,
        "y": 52.3,
        "label": "OUT",
        "pin": 3,
        "side": "bottom"
      },
      "reset": {
        "x": 50,
        "y": 52.3,
        "label": "RESET",
        "pin": 4,
        "side": "bottom"
      }
    }
  },
  "ic.ne556": {
    "width": 126,
    "height": 52,
    "origWidth": 126,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "disch1": {
        "x": 18,
        "y": 48.5,
        "label": "DISCH1",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 14,
        "side": "top"
      },
      "thresh1": {
        "x": 33,
        "y": 48.5,
        "label": "THRESH1",
        "pin": 2,
        "side": "bottom"
      },
      "disch2": {
        "x": 33,
        "y": 3.5,
        "label": "DISCH2",
        "pin": 13,
        "side": "top"
      },
      "ctrl1": {
        "x": 48,
        "y": 48.5,
        "label": "CTRL1",
        "pin": 3,
        "side": "bottom"
      },
      "thresh2": {
        "x": 48,
        "y": 3.5,
        "label": "THRESH2",
        "pin": 12,
        "side": "top"
      },
      "reset1": {
        "x": 63,
        "y": 48.5,
        "label": "RESET1",
        "pin": 4,
        "side": "bottom"
      },
      "ctrl2": {
        "x": 63,
        "y": 3.5,
        "label": "CTRL2",
        "pin": 11,
        "side": "top"
      },
      "out1": {
        "x": 78,
        "y": 48.5,
        "label": "OUT1",
        "pin": 5,
        "side": "bottom"
      },
      "reset2": {
        "x": 78,
        "y": 3.5,
        "label": "RESET2",
        "pin": 10,
        "side": "top"
      },
      "trig1": {
        "x": 93,
        "y": 48.5,
        "label": "TRIG1",
        "pin": 6,
        "side": "bottom"
      },
      "out2": {
        "x": 93,
        "y": 3.5,
        "label": "OUT2",
        "pin": 9,
        "side": "top"
      },
      "gnd": {
        "x": 108,
        "y": 48.5,
        "label": "GND",
        "pin": 7,
        "side": "bottom"
      },
      "trig2": {
        "x": 108,
        "y": 3.5,
        "label": "TRIG2",
        "pin": 8,
        "side": "top"
      }
    }
  },
  "ic.opamp": {
    "width": 55,
    "height": 55,
    "origWidth": 76,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 3,
      "w": 1020,
      "h": 1018,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "nc": {
        "x": 4.9,
        "y": 2.8,
        "label": "NC",
        "role": "nc",
        "side": "top"
      },
      "positive_supply": {
        "x": 20,
        "y": 2.8,
        "label": "V+",
        "role": "power",
        "side": "top"
      },
      "output": {
        "x": 35,
        "y": 2.8,
        "label": "OUT",
        "role": "analog",
        "side": "top"
      },
      "offset_n2": {
        "x": 50,
        "y": 2.8,
        "label": "OFFSET_N2",
        "role": "analog",
        "side": "top"
      },
      "offset_n1": {
        "x": 4.9,
        "y": 52.3,
        "label": "OFFSET_N1",
        "role": "analog",
        "side": "bottom"
      },
      "inverting": {
        "x": 20,
        "y": 52.3,
        "label": "IN-",
        "role": "analog",
        "side": "bottom"
      },
      "non_inverting": {
        "x": 35,
        "y": 52.3,
        "label": "IN+",
        "role": "analog",
        "side": "bottom"
      },
      "negative_supply": {
        "x": 50,
        "y": 52.3,
        "label": "V-",
        "role": "power",
        "side": "bottom"
      }
    }
  },
  "ic.pcf8574": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "a0": {
        "x": 18,
        "y": 48.5,
        "label": "A0",
        "pin": 1,
        "side": "bottom"
      },
      "vcc": {
        "x": 18,
        "y": 3.5,
        "label": "VCC",
        "pin": 16,
        "side": "top"
      },
      "a1": {
        "x": 33,
        "y": 48.5,
        "label": "A1",
        "pin": 2,
        "side": "bottom"
      },
      "sda": {
        "x": 33,
        "y": 3.5,
        "label": "SDA",
        "pin": 15,
        "side": "top"
      },
      "a2": {
        "x": 48,
        "y": 48.5,
        "label": "A2",
        "pin": 3,
        "side": "bottom"
      },
      "scl": {
        "x": 48,
        "y": 3.5,
        "label": "SCL",
        "pin": 14,
        "side": "top"
      },
      "p0": {
        "x": 63,
        "y": 48.5,
        "label": "P0",
        "pin": 4,
        "side": "bottom"
      },
      "int_pin": {
        "x": 63,
        "y": 3.5,
        "label": "INT_PIN",
        "pin": 13,
        "side": "top"
      },
      "p1": {
        "x": 78,
        "y": 48.5,
        "label": "P1",
        "pin": 5,
        "side": "bottom"
      },
      "p7": {
        "x": 78,
        "y": 3.5,
        "label": "P7",
        "pin": 12,
        "side": "top"
      },
      "p2": {
        "x": 93,
        "y": 48.5,
        "label": "P2",
        "pin": 6,
        "side": "bottom"
      },
      "p6": {
        "x": 93,
        "y": 3.5,
        "label": "P6",
        "pin": 11,
        "side": "top"
      },
      "p3": {
        "x": 108,
        "y": 48.5,
        "label": "P3",
        "pin": 7,
        "side": "bottom"
      },
      "p5": {
        "x": 108,
        "y": 3.5,
        "label": "P5",
        "pin": 10,
        "side": "top"
      },
      "gnd": {
        "x": 123,
        "y": 48.5,
        "label": "GND",
        "pin": 8,
        "side": "bottom"
      },
      "p4": {
        "x": 123,
        "y": 3.5,
        "label": "P4",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "ic.ram": {
    "width": 218,
    "height": 100,
    "origWidth": 168,
    "origHeight": 77,
    "trim": {
      "x": 2,
      "y": 277,
      "w": 1020,
      "h": 470,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 11.3,
        "y": 4,
        "label": "VCC",
        "role": "power",
        "side": "top"
      },
      "we": {
        "x": 26.3,
        "y": 4,
        "label": "WE",
        "role": "control",
        "side": "top"
      },
      "a13": {
        "x": 41.2,
        "y": 4,
        "label": "A13",
        "role": "input",
        "side": "top"
      },
      "a8": {
        "x": 56.4,
        "y": 4,
        "label": "A8",
        "role": "input",
        "side": "top"
      },
      "a9": {
        "x": 71.4,
        "y": 4,
        "label": "A9",
        "role": "input",
        "side": "top"
      },
      "a11": {
        "x": 86.4,
        "y": 4,
        "label": "A11",
        "role": "input",
        "side": "top"
      },
      "oe": {
        "x": 101.3,
        "y": 4,
        "label": "OE",
        "role": "control",
        "side": "top"
      },
      "a10": {
        "x": 116.5,
        "y": 4,
        "label": "A10",
        "role": "input",
        "side": "top"
      },
      "cs": {
        "x": 131.4,
        "y": 4,
        "label": "CS",
        "role": "control",
        "side": "top"
      },
      "io7": {
        "x": 146.4,
        "y": 4,
        "label": "IO7",
        "role": "bidirectional",
        "side": "top"
      },
      "io6": {
        "x": 161.5,
        "y": 4,
        "label": "IO6",
        "role": "bidirectional",
        "side": "top"
      },
      "io5": {
        "x": 176.5,
        "y": 4,
        "label": "IO5",
        "role": "bidirectional",
        "side": "top"
      },
      "io4": {
        "x": 191.5,
        "y": 4,
        "label": "IO4",
        "role": "bidirectional",
        "side": "top"
      },
      "io3": {
        "x": 206.4,
        "y": 4,
        "label": "IO3",
        "role": "bidirectional",
        "side": "top"
      },
      "a14": {
        "x": 10.5,
        "y": 96,
        "label": "A14",
        "role": "input",
        "side": "bottom"
      },
      "a12": {
        "x": 26.4,
        "y": 96,
        "label": "A12",
        "role": "input",
        "side": "bottom"
      },
      "a7": {
        "x": 40.4,
        "y": 96,
        "label": "A7",
        "role": "input",
        "side": "bottom"
      },
      "a6": {
        "x": 56.5,
        "y": 96,
        "label": "A6",
        "role": "input",
        "side": "bottom"
      },
      "a5": {
        "x": 72,
        "y": 96,
        "label": "A5",
        "role": "input",
        "side": "bottom"
      },
      "a4": {
        "x": 86.4,
        "y": 96,
        "label": "A4",
        "role": "input",
        "side": "bottom"
      },
      "a3": {
        "x": 100.5,
        "y": 96,
        "label": "A3",
        "role": "input",
        "side": "bottom"
      },
      "a2": {
        "x": 116.5,
        "y": 96,
        "label": "A2",
        "role": "input",
        "side": "bottom"
      },
      "a1": {
        "x": 131.3,
        "y": 96,
        "label": "A1",
        "role": "input",
        "side": "bottom"
      },
      "addr": {
        "x": 146.4,
        "y": 96,
        "label": "A0/ADDR",
        "role": "input",
        "side": "bottom"
      },
      "data": {
        "x": 161,
        "y": 96,
        "label": "IO0/DATA",
        "role": "bidirectional",
        "side": "bottom"
      },
      "io1": {
        "x": 176.2,
        "y": 96,
        "label": "IO1",
        "role": "bidirectional",
        "side": "bottom"
      },
      "io2": {
        "x": 190.8,
        "y": 96,
        "label": "IO2",
        "role": "bidirectional",
        "side": "bottom"
      },
      "gnd": {
        "x": 206.7,
        "y": 96,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "ic.timer_555": {
    "width": 55,
    "height": 55,
    "origWidth": 76,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 3,
      "w": 1020,
      "h": 1018,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 4.9,
        "y": 2.8,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "disch": {
        "x": 20,
        "y": 2.8,
        "label": "DISCH",
        "pin": 7,
        "side": "top"
      },
      "thresh": {
        "x": 35,
        "y": 2.8,
        "label": "THRESH",
        "pin": 6,
        "side": "top"
      },
      "ctrl": {
        "x": 50,
        "y": 2.8,
        "label": "CTRL",
        "pin": 5,
        "side": "top"
      },
      "gnd": {
        "x": 4.9,
        "y": 52.3,
        "label": "GND",
        "pin": 1,
        "side": "bottom"
      },
      "trig": {
        "x": 20,
        "y": 52.3,
        "label": "TRIG",
        "pin": 2,
        "side": "bottom"
      },
      "out": {
        "x": 35,
        "y": 52.3,
        "label": "OUT",
        "pin": 3,
        "side": "bottom"
      },
      "reset": {
        "x": 50,
        "y": 52.3,
        "label": "RESET",
        "pin": 4,
        "side": "bottom"
      }
    }
  },
  "ic.tl072": {
    "width": 81,
    "height": 52,
    "origWidth": 81,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "out1": {
        "x": 18,
        "y": 48.5,
        "label": "OUT1",
        "pin": 1,
        "side": "bottom"
      },
      "v_pos": {
        "x": 18,
        "y": 3.5,
        "label": "V_POS",
        "pin": 8,
        "side": "top"
      },
      "in1_neg": {
        "x": 33,
        "y": 48.5,
        "label": "IN1_NEG",
        "pin": 2,
        "side": "bottom"
      },
      "out2": {
        "x": 33,
        "y": 3.5,
        "label": "OUT2",
        "pin": 7,
        "side": "top"
      },
      "in1_pos": {
        "x": 48,
        "y": 48.5,
        "label": "IN1_POS",
        "pin": 3,
        "side": "bottom"
      },
      "in2_neg": {
        "x": 48,
        "y": 3.5,
        "label": "IN2_NEG",
        "pin": 6,
        "side": "top"
      },
      "v_neg": {
        "x": 63,
        "y": 48.5,
        "label": "V_NEG",
        "pin": 4,
        "side": "bottom"
      },
      "in2_pos": {
        "x": 63,
        "y": 3.5,
        "label": "IN2_POS",
        "pin": 5,
        "side": "top"
      }
    }
  },
  "ic.uln2003": {
    "width": 141,
    "height": 52,
    "origWidth": 141,
    "origHeight": 72,
    "trim": null,
    "ports": {
      "in1": {
        "x": 18,
        "y": 48.5,
        "label": "IN1",
        "pin": 1,
        "side": "bottom"
      },
      "out1": {
        "x": 18,
        "y": 3.5,
        "label": "OUT1",
        "pin": 16,
        "side": "top"
      },
      "in2": {
        "x": 33,
        "y": 48.5,
        "label": "IN2",
        "pin": 2,
        "side": "bottom"
      },
      "out2": {
        "x": 33,
        "y": 3.5,
        "label": "OUT2",
        "pin": 15,
        "side": "top"
      },
      "in3": {
        "x": 48,
        "y": 48.5,
        "label": "IN3",
        "pin": 3,
        "side": "bottom"
      },
      "out3": {
        "x": 48,
        "y": 3.5,
        "label": "OUT3",
        "pin": 14,
        "side": "top"
      },
      "in4": {
        "x": 63,
        "y": 48.5,
        "label": "IN4",
        "pin": 4,
        "side": "bottom"
      },
      "out4": {
        "x": 63,
        "y": 3.5,
        "label": "OUT4",
        "pin": 13,
        "side": "top"
      },
      "in5": {
        "x": 78,
        "y": 48.5,
        "label": "IN5",
        "pin": 5,
        "side": "bottom"
      },
      "out5": {
        "x": 78,
        "y": 3.5,
        "label": "OUT5",
        "pin": 12,
        "side": "top"
      },
      "in6": {
        "x": 93,
        "y": 48.5,
        "label": "IN6",
        "pin": 6,
        "side": "bottom"
      },
      "out6": {
        "x": 93,
        "y": 3.5,
        "label": "OUT6",
        "pin": 11,
        "side": "top"
      },
      "in7": {
        "x": 108,
        "y": 48.5,
        "label": "IN7",
        "pin": 7,
        "side": "bottom"
      },
      "out7": {
        "x": 108,
        "y": 3.5,
        "label": "OUT7",
        "pin": 10,
        "side": "top"
      },
      "gnd": {
        "x": 123,
        "y": 48.5,
        "label": "GND",
        "pin": 8,
        "side": "bottom"
      },
      "com": {
        "x": 123,
        "y": 3.5,
        "label": "COM",
        "pin": 9,
        "side": "top"
      }
    }
  },
  "instrument.ammeter": {
    "width": 96,
    "height": 113,
    "origWidth": 96,
    "origHeight": 113,
    "trim": {
      "x": 78,
      "y": 2,
      "w": 868,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 38,
        "y": 108.5,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 57.9,
        "y": 108.5,
        "label": "NEGATIVE"
      }
    }
  },
  "instrument.voltmeter": {
    "width": 96,
    "height": 113,
    "origWidth": 96,
    "origHeight": 113,
    "trim": {
      "x": 78,
      "y": 2,
      "w": 868,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 38,
        "y": 108.5,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 57.9,
        "y": 108.5,
        "label": "NEGATIVE"
      }
    }
  },
  "interface.uart": {
    "width": 144,
    "height": 55,
    "origWidth": 144,
    "origHeight": 55,
    "trim": {
      "x": 2,
      "y": 318,
      "w": 1020,
      "h": 388,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "label": "5V",
        "x": 137.9,
        "y": 13.3
      },
      "3v3": {
        "label": "3V3",
        "x": 137.8,
        "y": 21.7
      },
      "gnd": {
        "label": "GND",
        "x": 137.9,
        "y": 30.1
      },
      "tx": {
        "label": "TXD",
        "x": 137.8,
        "y": 38.5
      },
      "rx": {
        "label": "RXD",
        "x": 137.9,
        "y": 47
      }
    }
  },
  "logic.d_flipflop": {
    "width": 114,
    "height": 55,
    "origWidth": 140,
    "origHeight": 67,
    "trim": {
      "x": 2,
      "y": 267,
      "w": 1020,
      "h": 490,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12,
        "y": 2.2,
        "label": "VCC",
        "role": "power",
        "side": "top"
      },
      "clr2": {
        "x": 27,
        "y": 2.2,
        "label": "2CLR",
        "role": "control",
        "side": "top"
      },
      "d2": {
        "x": 42,
        "y": 2.2,
        "label": "2D",
        "role": "input",
        "side": "top"
      },
      "clk2": {
        "x": 56.9,
        "y": 2.2,
        "label": "2CLK",
        "role": "clock",
        "side": "top"
      },
      "pre2": {
        "x": 71.9,
        "y": 2.2,
        "label": "2PRE",
        "role": "control",
        "side": "top"
      },
      "q2": {
        "x": 86.9,
        "y": 2.2,
        "label": "2Q",
        "role": "output",
        "side": "top"
      },
      "q2_bar": {
        "x": 101.9,
        "y": 2.2,
        "label": "2Q_BAR",
        "role": "output",
        "side": "top"
      },
      "clr1": {
        "x": 12,
        "y": 52.8,
        "label": "1CLR",
        "role": "control",
        "side": "bottom"
      },
      "d": {
        "x": 27,
        "y": 52.8,
        "label": "1D",
        "role": "input",
        "side": "bottom"
      },
      "clk": {
        "x": 42,
        "y": 52.8,
        "label": "1CLK",
        "role": "clock",
        "side": "bottom"
      },
      "pre1": {
        "x": 56.9,
        "y": 52.8,
        "label": "1PRE",
        "role": "control",
        "side": "bottom"
      },
      "q": {
        "x": 71.9,
        "y": 52.8,
        "label": "1Q",
        "role": "output",
        "side": "bottom"
      },
      "q_bar": {
        "x": 86.9,
        "y": 52.8,
        "label": "1Q_BAR",
        "role": "output",
        "side": "bottom"
      },
      "gnd": {
        "x": 101.9,
        "y": 52.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_mega": {
    "width": 460,
    "height": 228,
    "origWidth": 460,
    "origHeight": 228,
    "trim": {
      "x": 101,
      "y": 308,
      "w": 822,
      "h": 408,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "scl": {
        "x": 107.6,
        "y": 11.1,
        "label": "SCL",
        "role": "digital",
        "side": "top"
      },
      "sda": {
        "x": 118.4,
        "y": 11.1,
        "label": "SDA",
        "role": "digital",
        "side": "top"
      },
      "aref": {
        "x": 129.3,
        "y": 11.1,
        "label": "AREF",
        "role": "control",
        "side": "top"
      },
      "gnd2": {
        "x": 140,
        "y": 11.1,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "d13": {
        "x": 150.7,
        "y": 11.1,
        "label": "D13",
        "role": "digital",
        "side": "top"
      },
      "d12": {
        "x": 161.7,
        "y": 11.1,
        "label": "D12",
        "role": "digital",
        "side": "top"
      },
      "d11": {
        "x": 172.4,
        "y": 11.1,
        "label": "D11",
        "role": "digital",
        "side": "top"
      },
      "d10": {
        "x": 183.1,
        "y": 11.1,
        "label": "D10",
        "role": "digital",
        "side": "top"
      },
      "d9": {
        "x": 193.9,
        "y": 11.1,
        "label": "D9",
        "role": "digital",
        "side": "top"
      },
      "d8": {
        "x": 204.8,
        "y": 11.1,
        "label": "D8",
        "role": "digital",
        "side": "top"
      },
      "d7": {
        "x": 221.9,
        "y": 11.1,
        "label": "D7",
        "role": "digital",
        "side": "top"
      },
      "d6": {
        "x": 232.8,
        "y": 11.1,
        "label": "D6",
        "role": "digital",
        "side": "top"
      },
      "d5": {
        "x": 243.5,
        "y": 11.1,
        "label": "D5",
        "role": "digital",
        "side": "top"
      },
      "d4": {
        "x": 254.1,
        "y": 11.1,
        "label": "D4",
        "role": "digital",
        "side": "top"
      },
      "d3": {
        "x": 265,
        "y": 11.2,
        "label": "D3",
        "role": "digital",
        "side": "top"
      },
      "d2": {
        "x": 275.9,
        "y": 11.1,
        "label": "D2",
        "role": "digital",
        "side": "top"
      },
      "d1": {
        "x": 286.6,
        "y": 11.1,
        "label": "TX1",
        "role": "digital",
        "side": "top"
      },
      "d0": {
        "x": 297.3,
        "y": 11.1,
        "label": "RX0",
        "role": "digital",
        "side": "top"
      },
      "d14": {
        "x": 312.4,
        "y": 11.1,
        "label": "TX3",
        "role": "digital",
        "side": "top"
      },
      "d15": {
        "x": 323.2,
        "y": 11.1,
        "label": "RX3",
        "role": "digital",
        "side": "top"
      },
      "d16": {
        "x": 334.1,
        "y": 11.1,
        "label": "TX2",
        "role": "digital",
        "side": "top"
      },
      "d17": {
        "x": 344.8,
        "y": 11.1,
        "label": "RX2",
        "role": "digital",
        "side": "top"
      },
      "d18": {
        "x": 355.5,
        "y": 11.1,
        "label": "TX1",
        "role": "digital",
        "side": "top"
      },
      "d19": {
        "x": 366.3,
        "y": 11.1,
        "label": "RX1",
        "role": "digital",
        "side": "top"
      },
      "d20": {
        "x": 377.2,
        "y": 11.1,
        "label": "SDA",
        "role": "digital",
        "side": "top"
      },
      "d21": {
        "x": 387.8,
        "y": 11.1,
        "label": "SCL",
        "role": "digital",
        "side": "top"
      },
      "nc": {
        "x": 135.8,
        "y": 214.6,
        "label": "NC",
        "role": "control",
        "side": "bottom"
      },
      "ioref": {
        "x": 146.6,
        "y": 214.6,
        "label": "IOREF",
        "role": "power",
        "side": "bottom"
      },
      "reset": {
        "x": 157.3,
        "y": 214.6,
        "label": "RESET",
        "role": "control",
        "side": "bottom"
      },
      "3v3": {
        "x": 168,
        "y": 214.6,
        "label": "3.3V",
        "role": "power",
        "side": "bottom"
      },
      "5v": {
        "x": 178.9,
        "y": 214.6,
        "label": "5V",
        "role": "power",
        "side": "bottom"
      },
      "gnd": {
        "x": 189.7,
        "y": 214.6,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gnd1": {
        "x": 200.3,
        "y": 214.6,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "vin": {
        "x": 211,
        "y": 214.6,
        "label": "VIN",
        "role": "power",
        "side": "bottom"
      },
      "a0": {
        "x": 232.8,
        "y": 214.6,
        "label": "A0",
        "role": "analog",
        "side": "bottom"
      },
      "a1": {
        "x": 243.4,
        "y": 214.6,
        "label": "A1",
        "role": "analog",
        "side": "bottom"
      },
      "a2": {
        "x": 254.1,
        "y": 214.6,
        "label": "A2",
        "role": "analog",
        "side": "bottom"
      },
      "a3": {
        "x": 265.1,
        "y": 214.6,
        "label": "A3",
        "role": "analog",
        "side": "bottom"
      },
      "a4": {
        "x": 275.9,
        "y": 214.6,
        "label": "A4",
        "role": "analog",
        "side": "bottom"
      },
      "a5": {
        "x": 286.5,
        "y": 214.6,
        "label": "A5",
        "role": "analog",
        "side": "bottom"
      },
      "a6": {
        "x": 297.3,
        "y": 214.6,
        "label": "A6",
        "role": "analog",
        "side": "bottom"
      },
      "a7": {
        "x": 308.2,
        "y": 214.6,
        "label": "A7",
        "role": "analog",
        "side": "bottom"
      },
      "a8": {
        "x": 329.6,
        "y": 214.6,
        "label": "A8",
        "role": "analog",
        "side": "bottom"
      },
      "a9": {
        "x": 340.4,
        "y": 214.7,
        "label": "A9",
        "role": "analog",
        "side": "bottom"
      },
      "a10": {
        "x": 351.3,
        "y": 214.6,
        "label": "A10",
        "role": "analog",
        "side": "bottom"
      },
      "a11": {
        "x": 362.1,
        "y": 214.6,
        "label": "A11",
        "role": "analog",
        "side": "bottom"
      },
      "a12": {
        "x": 372.8,
        "y": 214.6,
        "label": "A12",
        "role": "analog",
        "side": "bottom"
      },
      "a13": {
        "x": 383.5,
        "y": 214.6,
        "label": "A13",
        "role": "analog",
        "side": "bottom"
      },
      "a14": {
        "x": 394.4,
        "y": 214.6,
        "label": "A14",
        "role": "analog",
        "side": "bottom"
      },
      "a15": {
        "x": 405.2,
        "y": 214.6,
        "label": "A15",
        "role": "analog",
        "side": "bottom"
      },
      "5v_r1": {
        "x": 432,
        "y": 203.6,
        "label": "5V",
        "role": "power",
        "side": "right",
        "col": 0,
        "row": 0
      },
      "5v_r2": {
        "x": 442.8,
        "y": 203.6,
        "label": "5V",
        "role": "power",
        "side": "right",
        "col": 1,
        "row": 0
      },
      "d22": {
        "x": 432.1,
        "y": 192.9,
        "label": "D22",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 1
      },
      "d23": {
        "x": 442.8,
        "y": 193,
        "label": "D23",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 1
      },
      "d24": {
        "x": 432,
        "y": 182.4,
        "label": "D24",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 2
      },
      "d25": {
        "x": 442.9,
        "y": 182.4,
        "label": "D25",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 2
      },
      "d26": {
        "x": 432,
        "y": 171.1,
        "label": "D26",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 3
      },
      "d27": {
        "x": 442.8,
        "y": 171.2,
        "label": "D27",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 3
      },
      "d28": {
        "x": 432,
        "y": 160.5,
        "label": "D28",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 4
      },
      "d29": {
        "x": 442.8,
        "y": 160.6,
        "label": "D29",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 4
      },
      "d30": {
        "x": 432.1,
        "y": 149.9,
        "label": "D30",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 5
      },
      "d31": {
        "x": 442.9,
        "y": 150,
        "label": "D31",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 5
      },
      "d32": {
        "x": 432,
        "y": 139.4,
        "label": "D32",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 6
      },
      "d33": {
        "x": 442.8,
        "y": 139.3,
        "label": "D33",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 6
      },
      "d34": {
        "x": 432,
        "y": 128.1,
        "label": "D34",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 7
      },
      "d35": {
        "x": 442.8,
        "y": 128.2,
        "label": "D35",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 7
      },
      "d36": {
        "x": 432,
        "y": 117.5,
        "label": "D36",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 8
      },
      "d37": {
        "x": 442.8,
        "y": 117.6,
        "label": "D37",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 8
      },
      "d38": {
        "x": 432,
        "y": 107,
        "label": "D38",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 9
      },
      "d39": {
        "x": 442.8,
        "y": 106.9,
        "label": "D39",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 9
      },
      "d40": {
        "x": 432,
        "y": 96.3,
        "label": "D40",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 10
      },
      "d41": {
        "x": 442.7,
        "y": 96.3,
        "label": "D41",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 10
      },
      "d42": {
        "x": 432,
        "y": 85.1,
        "label": "D42",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 11
      },
      "d43": {
        "x": 442.8,
        "y": 85.1,
        "label": "D43",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 11
      },
      "d44": {
        "x": 432.1,
        "y": 74.5,
        "label": "D44",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 12
      },
      "d45": {
        "x": 442.8,
        "y": 74.6,
        "label": "D45",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 12
      },
      "d46": {
        "x": 432,
        "y": 63.9,
        "label": "D46",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 13
      },
      "d47": {
        "x": 442.8,
        "y": 63.9,
        "label": "D47",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 13
      },
      "d48": {
        "x": 432,
        "y": 53.3,
        "label": "D48",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 14
      },
      "d49": {
        "x": 442.8,
        "y": 53.4,
        "label": "D49",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 14
      },
      "d50": {
        "x": 432,
        "y": 42.1,
        "label": "D50",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 15
      },
      "d51": {
        "x": 442.8,
        "y": 42.1,
        "label": "D51",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 15
      },
      "d52": {
        "x": 432.1,
        "y": 31.4,
        "label": "D52",
        "role": "digital",
        "side": "right",
        "col": 0,
        "row": 16
      },
      "d53": {
        "x": 442.8,
        "y": 31.5,
        "label": "D53",
        "role": "digital",
        "side": "right",
        "col": 1,
        "row": 16
      },
      "gnd_r1": {
        "x": 432,
        "y": 20.9,
        "label": "GND",
        "role": "ground",
        "side": "right",
        "col": 0,
        "row": 17
      },
      "gnd_r2": {
        "x": 442.9,
        "y": 20.9,
        "label": "GND",
        "role": "ground",
        "side": "right",
        "col": 1,
        "row": 17
      }
    }
  },
  "mcu.arduino_nano": {
    "width": 274,
    "height": 107,
    "origWidth": 258,
    "origHeight": 101,
    "trim": {
      "x": 101,
      "y": 351,
      "w": 822,
      "h": 322,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "d12": {
        "x": 35.2,
        "y": 8,
        "label": "D12",
        "role": "digital",
        "side": "top"
      },
      "d11": {
        "x": 50.2,
        "y": 8,
        "label": "D11",
        "role": "digital",
        "side": "top"
      },
      "d10": {
        "x": 65.2,
        "y": 8,
        "label": "D10",
        "role": "digital",
        "side": "top"
      },
      "d9": {
        "x": 80.3,
        "y": 8,
        "label": "D9",
        "role": "digital",
        "side": "top"
      },
      "d8": {
        "x": 95.3,
        "y": 8,
        "label": "D8",
        "role": "digital",
        "side": "top"
      },
      "d7": {
        "x": 110.3,
        "y": 8,
        "label": "D7",
        "role": "digital",
        "side": "top"
      },
      "d6": {
        "x": 125.3,
        "y": 8,
        "label": "D6",
        "role": "digital",
        "side": "top"
      },
      "d5": {
        "x": 140.3,
        "y": 8,
        "label": "D5",
        "role": "digital",
        "side": "top"
      },
      "d4": {
        "x": 155.3,
        "y": 8,
        "label": "D4",
        "role": "digital",
        "side": "top"
      },
      "d3": {
        "x": 170.3,
        "y": 8,
        "label": "D3",
        "role": "digital",
        "side": "top"
      },
      "d2": {
        "x": 185.3,
        "y": 8,
        "label": "D2",
        "role": "digital",
        "side": "top"
      },
      "gnd2": {
        "x": 200.4,
        "y": 8,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "rst2": {
        "x": 215.4,
        "y": 8,
        "label": "RST",
        "role": "control",
        "side": "top"
      },
      "d0": {
        "x": 230.5,
        "y": 8,
        "label": "RX0",
        "role": "digital",
        "side": "top"
      },
      "d1": {
        "x": 245.5,
        "y": 8,
        "label": "TX1",
        "role": "digital",
        "side": "top"
      },
      "d13": {
        "x": 35.2,
        "y": 99,
        "label": "D13",
        "role": "digital",
        "side": "bottom"
      },
      "3v3": {
        "x": 50.2,
        "y": 99,
        "label": "3V3",
        "role": "power",
        "side": "bottom"
      },
      "aref": {
        "x": 65.2,
        "y": 99,
        "label": "REF",
        "role": "control",
        "side": "bottom"
      },
      "a0": {
        "x": 80.3,
        "y": 99,
        "label": "A0",
        "role": "analog",
        "side": "bottom"
      },
      "a1": {
        "x": 95.3,
        "y": 99,
        "label": "A1",
        "role": "analog",
        "side": "bottom"
      },
      "a2": {
        "x": 110.3,
        "y": 99,
        "label": "A2",
        "role": "analog",
        "side": "bottom"
      },
      "a3": {
        "x": 125.3,
        "y": 99,
        "label": "A3",
        "role": "analog",
        "side": "bottom"
      },
      "a4": {
        "x": 140.3,
        "y": 99,
        "label": "A4",
        "role": "analog",
        "side": "bottom"
      },
      "a5": {
        "x": 155.3,
        "y": 99,
        "label": "A5",
        "role": "analog",
        "side": "bottom"
      },
      "a6": {
        "x": 170.3,
        "y": 99,
        "label": "A6",
        "role": "analog",
        "side": "bottom"
      },
      "a7": {
        "x": 185.3,
        "y": 99,
        "label": "A7",
        "role": "analog",
        "side": "bottom"
      },
      "5v": {
        "x": 200.3,
        "y": 99,
        "label": "5V",
        "role": "power",
        "side": "bottom"
      },
      "reset": {
        "x": 215.4,
        "y": 99,
        "label": "RST",
        "role": "control",
        "side": "bottom"
      },
      "gnd": {
        "x": 230.5,
        "y": 99,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "vin": {
        "x": 245.5,
        "y": 99,
        "label": "VIN",
        "role": "power",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_uno": {
    "width": 360,
    "height": 256,
    "origWidth": 360,
    "origHeight": 256,
    "trim": {
      "x": 101,
      "y": 220,
      "w": 822,
      "h": 584,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "scl": {
        "x": 121.2,
        "y": 12.3,
        "label": "SCL",
        "role": "digital",
        "side": "top"
      },
      "sda": {
        "x": 133.4,
        "y": 12.3,
        "label": "SDA",
        "role": "digital",
        "side": "top"
      },
      "aref": {
        "x": 145.4,
        "y": 12.3,
        "label": "AREF",
        "role": "control",
        "side": "top"
      },
      "gnd2": {
        "x": 157.7,
        "y": 12.3,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "d13": {
        "x": 169.8,
        "y": 12.3,
        "label": "D13",
        "role": "digital",
        "side": "top"
      },
      "d12": {
        "x": 182,
        "y": 12.3,
        "label": "D12",
        "role": "digital",
        "side": "top"
      },
      "d11": {
        "x": 194,
        "y": 12.3,
        "label": "D11",
        "role": "digital",
        "side": "top"
      },
      "d10": {
        "x": 206.3,
        "y": 12.3,
        "label": "D10",
        "role": "digital",
        "side": "top"
      },
      "d9": {
        "x": 218.4,
        "y": 12.3,
        "label": "D9",
        "role": "digital",
        "side": "top"
      },
      "d8": {
        "x": 230.4,
        "y": 12.3,
        "label": "D8",
        "role": "digital",
        "side": "top"
      },
      "d7": {
        "x": 249.9,
        "y": 12.3,
        "label": "D7",
        "role": "digital",
        "side": "top"
      },
      "d6": {
        "x": 262.1,
        "y": 12.3,
        "label": "D6",
        "role": "digital",
        "side": "top"
      },
      "d5": {
        "x": 274.2,
        "y": 12.3,
        "label": "D5",
        "role": "digital",
        "side": "top"
      },
      "d4": {
        "x": 286.4,
        "y": 12.3,
        "label": "D4",
        "role": "digital",
        "side": "top"
      },
      "d3": {
        "x": 298.6,
        "y": 12.3,
        "label": "D3",
        "role": "digital",
        "side": "top"
      },
      "d2": {
        "x": 310.6,
        "y": 12.3,
        "label": "D2",
        "role": "digital",
        "side": "top"
      },
      "d1": {
        "x": 322.8,
        "y": 12.3,
        "label": "TX1",
        "role": "digital",
        "side": "top"
      },
      "d0": {
        "x": 334.8,
        "y": 12.3,
        "label": "RX0",
        "role": "digital",
        "side": "top"
      },
      "nc": {
        "x": 152.8,
        "y": 241.9,
        "label": "NC",
        "role": "control",
        "side": "bottom"
      },
      "ioref": {
        "x": 164.9,
        "y": 241.8,
        "label": "IOREF",
        "role": "power",
        "side": "bottom"
      },
      "reset": {
        "x": 177,
        "y": 241.8,
        "label": "RESET",
        "role": "control",
        "side": "bottom"
      },
      "3v3": {
        "x": 189.2,
        "y": 241.9,
        "label": "3.3V",
        "role": "power",
        "side": "bottom"
      },
      "5v": {
        "x": 201.3,
        "y": 241.8,
        "label": "5V",
        "role": "power",
        "side": "bottom"
      },
      "gnd": {
        "x": 213.5,
        "y": 241.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gnd1": {
        "x": 225.7,
        "y": 241.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "vin": {
        "x": 237.8,
        "y": 241.9,
        "label": "VIN",
        "role": "power",
        "side": "bottom"
      },
      "a0": {
        "x": 262.1,
        "y": 241.8,
        "label": "A0",
        "role": "analog",
        "side": "bottom"
      },
      "a1": {
        "x": 274.2,
        "y": 241.8,
        "label": "A1",
        "role": "analog",
        "side": "bottom"
      },
      "a2": {
        "x": 286.4,
        "y": 241.9,
        "label": "A2",
        "role": "analog",
        "side": "bottom"
      },
      "a3": {
        "x": 298.5,
        "y": 241.8,
        "label": "A3",
        "role": "analog",
        "side": "bottom"
      },
      "a4": {
        "x": 310.6,
        "y": 241.8,
        "label": "A4",
        "role": "analog",
        "side": "bottom"
      },
      "a5": {
        "x": 322.8,
        "y": 241.9,
        "label": "A5",
        "role": "analog",
        "side": "bottom"
      }
    }
  },
  "mcu.esp32": {
    "width": 312,
    "height": 168,
    "origWidth": 258,
    "origHeight": 139,
    "trim": {
      "x": 101,
      "y": 291,
      "w": 822,
      "h": 442,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "3v3": {
        "x": 73.4,
        "y": 9.2,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "en": {
        "x": 88.4,
        "y": 9.2,
        "label": "EN",
        "role": "control",
        "side": "top"
      },
      "a0": {
        "x": 103.4,
        "y": 9.2,
        "label": "VP",
        "role": "analog",
        "side": "top"
      },
      "vn": {
        "x": 118.4,
        "y": 9.2,
        "label": "VN",
        "role": "analog",
        "side": "top"
      },
      "gpio34": {
        "x": 133.4,
        "y": 9.2,
        "label": "34",
        "role": "digital",
        "side": "top"
      },
      "gpio35": {
        "x": 148.4,
        "y": 9.2,
        "label": "35",
        "role": "digital",
        "side": "top"
      },
      "gpio32": {
        "x": 163.4,
        "y": 9.2,
        "label": "32",
        "role": "digital",
        "side": "top"
      },
      "gpio33": {
        "x": 178.4,
        "y": 9.2,
        "label": "33",
        "role": "digital",
        "side": "top"
      },
      "gpio25": {
        "x": 193.4,
        "y": 9.2,
        "label": "25",
        "role": "digital",
        "side": "top"
      },
      "gpio26": {
        "x": 208.4,
        "y": 9.2,
        "label": "26",
        "role": "digital",
        "side": "top"
      },
      "gpio27": {
        "x": 223.4,
        "y": 9.2,
        "label": "27",
        "role": "digital",
        "side": "top"
      },
      "gpio14": {
        "x": 238.3,
        "y": 9.2,
        "label": "14",
        "role": "digital",
        "side": "top"
      },
      "gpio12": {
        "x": 253.3,
        "y": 9.2,
        "label": "12",
        "role": "digital",
        "side": "top"
      },
      "gnd": {
        "x": 268.3,
        "y": 9.2,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "gpio13": {
        "x": 283.4,
        "y": 9.2,
        "label": "13",
        "role": "digital",
        "side": "top"
      },
      "vin": {
        "x": 73.4,
        "y": 158.8,
        "label": "VIN",
        "role": "power",
        "side": "bottom"
      },
      "gnd2": {
        "x": 88.4,
        "y": 158.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gpio23": {
        "x": 103.4,
        "y": 158.8,
        "label": "23",
        "role": "digital",
        "side": "bottom"
      },
      "gpio22": {
        "x": 118.4,
        "y": 158.8,
        "label": "22",
        "role": "digital",
        "side": "bottom"
      },
      "tx0": {
        "x": 133.4,
        "y": 158.8,
        "label": "TX0",
        "role": "digital",
        "side": "bottom"
      },
      "rx0": {
        "x": 148.4,
        "y": 158.8,
        "label": "RX0",
        "role": "digital",
        "side": "bottom"
      },
      "gpio21": {
        "x": 163.4,
        "y": 158.8,
        "label": "21",
        "role": "digital",
        "side": "bottom"
      },
      "gpio19": {
        "x": 178.4,
        "y": 158.8,
        "label": "19",
        "role": "digital",
        "side": "bottom"
      },
      "gpio18": {
        "x": 193.4,
        "y": 158.8,
        "label": "18",
        "role": "digital",
        "side": "bottom"
      },
      "gpio5": {
        "x": 208.4,
        "y": 158.8,
        "label": "5",
        "role": "digital",
        "side": "bottom"
      },
      "tx2": {
        "x": 223.4,
        "y": 158.8,
        "label": "TX2",
        "role": "digital",
        "side": "bottom"
      },
      "rx2": {
        "x": 238.3,
        "y": 158.8,
        "label": "RX2",
        "role": "digital",
        "side": "bottom"
      },
      "gpio4": {
        "x": 253.3,
        "y": 158.8,
        "label": "4",
        "role": "digital",
        "side": "bottom"
      },
      "gpio2": {
        "x": 268.3,
        "y": 158.8,
        "label": "2",
        "role": "digital",
        "side": "bottom"
      },
      "gpio15": {
        "x": 283.4,
        "y": 158.8,
        "label": "15",
        "role": "digital",
        "side": "bottom"
      }
    }
  },
  "mcu.esp32_nodemcu": {
    "width": 298,
    "height": 152,
    "origWidth": 318,
    "origHeight": 162,
    "trim": {
      "x": 101,
      "y": 303,
      "w": 822,
      "h": 418,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "5v": {
        "x": 17.1,
        "y": 8.4,
        "label": "5V",
        "role": "power",
        "side": "top"
      },
      "cmd": {
        "x": 32,
        "y": 8.4,
        "label": "CMD",
        "role": "digital",
        "side": "top"
      },
      "sd3": {
        "x": 47.1,
        "y": 8.4,
        "label": "SD3",
        "role": "digital",
        "side": "top"
      },
      "sd2": {
        "x": 62,
        "y": 8.4,
        "label": "SD2",
        "role": "digital",
        "side": "top"
      },
      "gpio13": {
        "x": 77.2,
        "y": 8.4,
        "label": "IO13",
        "role": "digital",
        "side": "top"
      },
      "gnd": {
        "x": 92.1,
        "y": 8.4,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "gpio12": {
        "x": 107.3,
        "y": 8.4,
        "label": "IO12",
        "role": "digital",
        "side": "top"
      },
      "gpio14": {
        "x": 122.2,
        "y": 8.4,
        "label": "IO14",
        "role": "digital",
        "side": "top"
      },
      "gpio27": {
        "x": 137.3,
        "y": 8.4,
        "label": "IO27",
        "role": "digital",
        "side": "top"
      },
      "gpio26": {
        "x": 152.3,
        "y": 8.4,
        "label": "IO26",
        "role": "digital",
        "side": "top"
      },
      "gpio25": {
        "x": 167.4,
        "y": 8.4,
        "label": "IO25",
        "role": "digital",
        "side": "top"
      },
      "gpio33": {
        "x": 182.4,
        "y": 8.4,
        "label": "IO33",
        "role": "digital",
        "side": "top"
      },
      "gpio32": {
        "x": 197.4,
        "y": 8.4,
        "label": "IO32",
        "role": "digital",
        "side": "top"
      },
      "gpio35": {
        "x": 212.5,
        "y": 8.4,
        "label": "IO35",
        "role": "digital",
        "side": "top"
      },
      "gpio34": {
        "x": 227.5,
        "y": 8.4,
        "label": "IO34",
        "role": "digital",
        "side": "top"
      },
      "vn": {
        "x": 242.5,
        "y": 8.4,
        "label": "VN",
        "role": "analog",
        "side": "top"
      },
      "vp": {
        "x": 257.5,
        "y": 8.4,
        "label": "VP",
        "role": "analog",
        "side": "top"
      },
      "en": {
        "x": 272.6,
        "y": 8.4,
        "label": "EN",
        "role": "control",
        "side": "top"
      },
      "3v3": {
        "x": 287.5,
        "y": 8.4,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "clk": {
        "x": 17.1,
        "y": 143.6,
        "label": "CLK",
        "role": "digital",
        "side": "bottom"
      },
      "sd0": {
        "x": 31.9,
        "y": 143.6,
        "label": "SD0",
        "role": "digital",
        "side": "bottom"
      },
      "sd1": {
        "x": 47.1,
        "y": 143.6,
        "label": "SD1",
        "role": "digital",
        "side": "bottom"
      },
      "gpio15": {
        "x": 62,
        "y": 143.6,
        "label": "IO15",
        "role": "digital",
        "side": "bottom"
      },
      "gpio2": {
        "x": 77.2,
        "y": 143.6,
        "label": "IO2",
        "role": "digital",
        "side": "bottom"
      },
      "gpio0": {
        "x": 92.1,
        "y": 143.6,
        "label": "IO0",
        "role": "digital",
        "side": "bottom"
      },
      "gpio4": {
        "x": 107.3,
        "y": 143.6,
        "label": "IO4",
        "role": "digital",
        "side": "bottom"
      },
      "gpio16": {
        "x": 122.2,
        "y": 143.6,
        "label": "IO16",
        "role": "digital",
        "side": "bottom"
      },
      "gpio17": {
        "x": 137.3,
        "y": 143.6,
        "label": "IO17",
        "role": "digital",
        "side": "bottom"
      },
      "gpio5": {
        "x": 152.3,
        "y": 143.6,
        "label": "IO5",
        "role": "digital",
        "side": "bottom"
      },
      "gpio18": {
        "x": 167.4,
        "y": 143.6,
        "label": "IO18",
        "role": "digital",
        "side": "bottom"
      },
      "gpio19": {
        "x": 182.4,
        "y": 143.6,
        "label": "IO19",
        "role": "digital",
        "side": "bottom"
      },
      "gnd2": {
        "x": 197.4,
        "y": 143.6,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gpio21": {
        "x": 212.5,
        "y": 143.6,
        "label": "IO21",
        "role": "digital",
        "side": "bottom"
      },
      "rx0": {
        "x": 227.5,
        "y": 143.6,
        "label": "RX0",
        "role": "digital",
        "side": "bottom"
      },
      "tx0": {
        "x": 242.5,
        "y": 143.6,
        "label": "TX0",
        "role": "digital",
        "side": "bottom"
      },
      "gpio22": {
        "x": 257.4,
        "y": 143.6,
        "label": "IO22",
        "role": "digital",
        "side": "bottom"
      },
      "gpio23": {
        "x": 272.6,
        "y": 143.6,
        "label": "IO23",
        "role": "digital",
        "side": "bottom"
      },
      "gnd3": {
        "x": 287.5,
        "y": 143.6,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "mcu.esp32_s3": {
    "width": 414,
    "height": 151,
    "origWidth": 363,
    "origHeight": 132,
    "trim": {
      "x": 101,
      "y": 362,
      "w": 822,
      "h": 300,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "3v3": {
        "x": 51,
        "y": 8.3,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "3v3_2": {
        "x": 66,
        "y": 8.3,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "rst": {
        "x": 81.1,
        "y": 8.3,
        "label": "RST",
        "role": "control",
        "side": "top"
      },
      "gpio4": {
        "x": 96.2,
        "y": 8.3,
        "label": "GPIO4",
        "role": "digital",
        "side": "top"
      },
      "gpio5": {
        "x": 111.3,
        "y": 8.3,
        "label": "GPIO5",
        "role": "digital",
        "side": "top"
      },
      "gpio6": {
        "x": 125.9,
        "y": 8.3,
        "label": "GPIO6",
        "role": "digital",
        "side": "top"
      },
      "gpio7": {
        "x": 141,
        "y": 8.3,
        "label": "GPIO7",
        "role": "digital",
        "side": "top"
      },
      "gpio15": {
        "x": 156.1,
        "y": 8.3,
        "label": "GPIO15",
        "role": "digital",
        "side": "top"
      },
      "gpio16": {
        "x": 171.2,
        "y": 8.3,
        "label": "GPIO16",
        "role": "digital",
        "side": "top"
      },
      "gpio17": {
        "x": 185.9,
        "y": 8.3,
        "label": "GPIO17",
        "role": "digital",
        "side": "top"
      },
      "gpio18": {
        "x": 201,
        "y": 8.3,
        "label": "GPIO18",
        "role": "digital",
        "side": "top"
      },
      "gpio8": {
        "x": 216.1,
        "y": 8.3,
        "label": "GPIO8",
        "role": "digital",
        "side": "top"
      },
      "gpio3": {
        "x": 231.2,
        "y": 8.3,
        "label": "GPIO3",
        "role": "digital",
        "side": "top"
      },
      "gpio46": {
        "x": 246.3,
        "y": 8.3,
        "label": "GPIO46",
        "role": "digital",
        "side": "top"
      },
      "gpio9": {
        "x": 260.9,
        "y": 8.3,
        "label": "GPIO9",
        "role": "digital",
        "side": "top"
      },
      "gpio10": {
        "x": 276,
        "y": 8.3,
        "label": "GPIO10",
        "role": "digital",
        "side": "top"
      },
      "gpio11": {
        "x": 291.1,
        "y": 8.3,
        "label": "GPIO11",
        "role": "digital",
        "side": "top"
      },
      "gpio12": {
        "x": 306.1,
        "y": 8.3,
        "label": "GPIO12",
        "role": "digital",
        "side": "top"
      },
      "gpio13": {
        "x": 320.9,
        "y": 8.3,
        "label": "GPIO13",
        "role": "digital",
        "side": "top"
      },
      "gpio14": {
        "x": 335.9,
        "y": 8.3,
        "label": "GPIO14",
        "role": "digital",
        "side": "top"
      },
      "5v": {
        "x": 351,
        "y": 8.3,
        "label": "5V",
        "role": "power",
        "side": "top"
      },
      "gnd": {
        "x": 366.1,
        "y": 8.3,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "gnd2": {
        "x": 51,
        "y": 142.7,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gnd3": {
        "x": 66,
        "y": 142.7,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gpio19": {
        "x": 81.1,
        "y": 142.7,
        "label": "GPIO19",
        "role": "digital",
        "side": "bottom"
      },
      "gpio20": {
        "x": 96.2,
        "y": 142.7,
        "label": "GPIO20",
        "role": "digital",
        "side": "bottom"
      },
      "gpio21": {
        "x": 111.3,
        "y": 142.7,
        "label": "GPIO21",
        "role": "digital",
        "side": "bottom"
      },
      "gpio47": {
        "x": 125.9,
        "y": 142.7,
        "label": "GPIO47",
        "role": "digital",
        "side": "bottom"
      },
      "gpio48": {
        "x": 141,
        "y": 142.7,
        "label": "GPIO48",
        "role": "digital",
        "side": "bottom"
      },
      "gpio45": {
        "x": 156.1,
        "y": 142.7,
        "label": "GPIO45",
        "role": "digital",
        "side": "bottom"
      },
      "gpio0": {
        "x": 171.2,
        "y": 142.7,
        "label": "GPIO0",
        "role": "digital",
        "side": "bottom"
      },
      "gpio35": {
        "x": 185.9,
        "y": 142.7,
        "label": "GPIO35",
        "role": "digital",
        "side": "bottom"
      },
      "gpio36": {
        "x": 201,
        "y": 142.7,
        "label": "GPIO36",
        "role": "digital",
        "side": "bottom"
      },
      "gpio37": {
        "x": 216.1,
        "y": 142.7,
        "label": "GPIO37",
        "role": "digital",
        "side": "bottom"
      },
      "gpio38": {
        "x": 231.2,
        "y": 142.7,
        "label": "GPIO38",
        "role": "digital",
        "side": "bottom"
      },
      "gpio39": {
        "x": 246.3,
        "y": 142.7,
        "label": "GPIO39",
        "role": "digital",
        "side": "bottom"
      },
      "gpio40": {
        "x": 260.9,
        "y": 142.7,
        "label": "GPIO40",
        "role": "digital",
        "side": "bottom"
      },
      "gpio41": {
        "x": 276,
        "y": 142.7,
        "label": "GPIO41",
        "role": "digital",
        "side": "bottom"
      },
      "gpio42": {
        "x": 291.1,
        "y": 142.7,
        "label": "GPIO42",
        "role": "digital",
        "side": "bottom"
      },
      "gpio2": {
        "x": 306.1,
        "y": 142.7,
        "label": "GPIO2",
        "role": "digital",
        "side": "bottom"
      },
      "gpio1": {
        "x": 320.9,
        "y": 142.7,
        "label": "GPIO1",
        "role": "digital",
        "side": "bottom"
      },
      "rx0": {
        "x": 335.9,
        "y": 142.7,
        "label": "RX0",
        "role": "digital",
        "side": "bottom"
      },
      "tx0": {
        "x": 351,
        "y": 142.7,
        "label": "TX0",
        "role": "digital",
        "side": "bottom"
      },
      "gnd4": {
        "x": 366.1,
        "y": 142.7,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "mcu.esp8266": {
    "width": 298,
    "height": 152,
    "origWidth": 318,
    "origHeight": 162,
    "trim": {
      "x": 101,
      "y": 303,
      "w": 822,
      "h": 418,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "5v": {
        "x": 17.1,
        "y": 8.4,
        "label": "5V",
        "role": "power",
        "side": "top"
      },
      "cmd": {
        "x": 32,
        "y": 8.4,
        "label": "CMD",
        "role": "digital",
        "side": "top"
      },
      "sd3": {
        "x": 47.1,
        "y": 8.4,
        "label": "SD3",
        "role": "digital",
        "side": "top"
      },
      "sd2": {
        "x": 62,
        "y": 8.4,
        "label": "SD2",
        "role": "digital",
        "side": "top"
      },
      "gpio13": {
        "x": 77.2,
        "y": 8.4,
        "label": "IO13",
        "role": "digital",
        "side": "top"
      },
      "gnd": {
        "x": 92.1,
        "y": 8.4,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "gpio12": {
        "x": 107.3,
        "y": 8.4,
        "label": "IO12",
        "role": "digital",
        "side": "top"
      },
      "gpio14": {
        "x": 122.2,
        "y": 8.4,
        "label": "IO14",
        "role": "digital",
        "side": "top"
      },
      "gpio27": {
        "x": 137.3,
        "y": 8.4,
        "label": "IO27",
        "role": "digital",
        "side": "top"
      },
      "gpio26": {
        "x": 152.3,
        "y": 8.4,
        "label": "IO26",
        "role": "digital",
        "side": "top"
      },
      "gpio25": {
        "x": 167.4,
        "y": 8.4,
        "label": "IO25",
        "role": "digital",
        "side": "top"
      },
      "gpio33": {
        "x": 182.4,
        "y": 8.4,
        "label": "IO33",
        "role": "digital",
        "side": "top"
      },
      "gpio32": {
        "x": 197.4,
        "y": 8.4,
        "label": "IO32",
        "role": "digital",
        "side": "top"
      },
      "gpio35": {
        "x": 212.5,
        "y": 8.4,
        "label": "IO35",
        "role": "digital",
        "side": "top"
      },
      "gpio34": {
        "x": 227.5,
        "y": 8.4,
        "label": "IO34",
        "role": "digital",
        "side": "top"
      },
      "vn": {
        "x": 242.5,
        "y": 8.4,
        "label": "VN",
        "role": "analog",
        "side": "top"
      },
      "vp": {
        "x": 257.5,
        "y": 8.4,
        "label": "VP",
        "role": "analog",
        "side": "top"
      },
      "en": {
        "x": 272.6,
        "y": 8.4,
        "label": "EN",
        "role": "control",
        "side": "top"
      },
      "3v3": {
        "x": 287.5,
        "y": 8.4,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "clk": {
        "x": 17.1,
        "y": 143.6,
        "label": "CLK",
        "role": "digital",
        "side": "bottom"
      },
      "sd0": {
        "x": 31.9,
        "y": 143.6,
        "label": "SD0",
        "role": "digital",
        "side": "bottom"
      },
      "sd1": {
        "x": 47.1,
        "y": 143.6,
        "label": "SD1",
        "role": "digital",
        "side": "bottom"
      },
      "gpio15": {
        "x": 62,
        "y": 143.6,
        "label": "IO15",
        "role": "digital",
        "side": "bottom"
      },
      "gpio2": {
        "x": 77.2,
        "y": 143.6,
        "label": "IO2",
        "role": "digital",
        "side": "bottom"
      },
      "gpio0": {
        "x": 92.1,
        "y": 143.6,
        "label": "IO0",
        "role": "digital",
        "side": "bottom"
      },
      "gpio4": {
        "x": 107.3,
        "y": 143.6,
        "label": "IO4",
        "role": "digital",
        "side": "bottom"
      },
      "gpio16": {
        "x": 122.2,
        "y": 143.6,
        "label": "IO16",
        "role": "digital",
        "side": "bottom"
      },
      "gpio17": {
        "x": 137.3,
        "y": 143.6,
        "label": "IO17",
        "role": "digital",
        "side": "bottom"
      },
      "gpio5": {
        "x": 152.3,
        "y": 143.6,
        "label": "IO5",
        "role": "digital",
        "side": "bottom"
      },
      "gpio18": {
        "x": 167.4,
        "y": 143.6,
        "label": "IO18",
        "role": "digital",
        "side": "bottom"
      },
      "gpio19": {
        "x": 182.4,
        "y": 143.6,
        "label": "IO19",
        "role": "digital",
        "side": "bottom"
      },
      "gnd2": {
        "x": 197.4,
        "y": 143.6,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "gpio21": {
        "x": 212.5,
        "y": 143.6,
        "label": "IO21",
        "role": "digital",
        "side": "bottom"
      },
      "rx0": {
        "x": 227.5,
        "y": 143.6,
        "label": "RX0",
        "role": "digital",
        "side": "bottom"
      },
      "tx0": {
        "x": 242.5,
        "y": 143.6,
        "label": "TX0",
        "role": "digital",
        "side": "bottom"
      },
      "gpio22": {
        "x": 257.4,
        "y": 143.6,
        "label": "IO22",
        "role": "digital",
        "side": "bottom"
      },
      "gpio23": {
        "x": 272.6,
        "y": 143.6,
        "label": "IO23",
        "role": "digital",
        "side": "bottom"
      },
      "gnd3": {
        "x": 287.5,
        "y": 143.6,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "mcu.raspberry_pi": {
    "width": 309,
    "height": 125,
    "origWidth": 348,
    "origHeight": 141,
    "trim": {
      "x": 101,
      "y": 346,
      "w": 822,
      "h": 332,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vbus": {
        "label": "VBUS",
        "x": 15.2,
        "y": 9.2
      },
      "vsys": {
        "label": "VSYS",
        "x": 30.3,
        "y": 9.2
      },
      "gnd": {
        "label": "GND",
        "x": 45.3,
        "y": 9.2
      },
      "3v3_en": {
        "label": "3V3_EN",
        "x": 60.3,
        "y": 9.2
      },
      "3v3": {
        "label": "3V3",
        "x": 75.4,
        "y": 9.2
      },
      "adc_vref": {
        "label": "ADC_VREF",
        "x": 90.4,
        "y": 9.2
      },
      "gp28": {
        "label": "GP28",
        "x": 105.4,
        "y": 9.2
      },
      "agnd": {
        "label": "AGND",
        "x": 120.3,
        "y": 9.2
      },
      "gp27": {
        "label": "GP27",
        "x": 135.3,
        "y": 9.2
      },
      "gp26": {
        "label": "GP26",
        "x": 150.4,
        "y": 9.2
      },
      "run": {
        "label": "RUN",
        "x": 165.2,
        "y": 9.2
      },
      "gp22": {
        "label": "GP22",
        "x": 180.3,
        "y": 9.2
      },
      "gnd2": {
        "label": "GND2",
        "x": 195.3,
        "y": 9.2
      },
      "gp21": {
        "label": "GP21",
        "x": 210.3,
        "y": 9.2
      },
      "gp20": {
        "label": "GP20",
        "x": 225.4,
        "y": 9.2
      },
      "gp19": {
        "label": "GP19",
        "x": 240.4,
        "y": 9.2
      },
      "gp18": {
        "label": "GP18",
        "x": 255.4,
        "y": 9.2
      },
      "gnd3": {
        "label": "GND3",
        "x": 270.5,
        "y": 9.2
      },
      "gp17": {
        "label": "GP17",
        "x": 285.5,
        "y": 9.2
      },
      "gp16": {
        "label": "GP16",
        "x": 300.5,
        "y": 9.2
      },
      "gp0": {
        "label": "GP0",
        "x": 15.2,
        "y": 115.6
      },
      "gp1": {
        "label": "GP1",
        "x": 30.3,
        "y": 115.6
      },
      "gnd4": {
        "label": "GND4",
        "x": 45.3,
        "y": 115.6
      },
      "gp2": {
        "label": "GP2",
        "x": 60.3,
        "y": 115.6
      },
      "gp3": {
        "label": "GP3",
        "x": 75.4,
        "y": 115.6
      },
      "gp4": {
        "label": "GP4",
        "x": 90.4,
        "y": 115.6
      },
      "gp5": {
        "label": "GP5",
        "x": 105.4,
        "y": 115.6
      },
      "gnd5": {
        "label": "GND5",
        "x": 120.3,
        "y": 115.6
      },
      "gp6": {
        "label": "GP6",
        "x": 135.3,
        "y": 115.6
      },
      "gp7": {
        "label": "GP7",
        "x": 150.4,
        "y": 115.6
      },
      "gp8": {
        "label": "GP8",
        "x": 165.2,
        "y": 115.6
      },
      "gp9": {
        "label": "GP9",
        "x": 180.3,
        "y": 115.6
      },
      "gnd6": {
        "label": "GND6",
        "x": 195.3,
        "y": 115.6
      },
      "gp10": {
        "label": "GP10",
        "x": 210.3,
        "y": 115.6
      },
      "gp11": {
        "label": "GP11",
        "x": 225.4,
        "y": 115.6
      },
      "gp12": {
        "label": "GP12",
        "x": 240.4,
        "y": 115.6
      },
      "gp13": {
        "label": "GP13",
        "x": 255.4,
        "y": 115.6
      },
      "gnd7": {
        "label": "GND7",
        "x": 270.5,
        "y": 115.6
      },
      "gp14": {
        "label": "GP14",
        "x": 285.5,
        "y": 115.6
      },
      "gp15": {
        "label": "GP15",
        "x": 300.5,
        "y": 115.6
      },
      "swclk": {
        "label": "SWCLK",
        "x": 296.8,
        "y": 47.3
      },
      "dbg_gnd": {
        "label": "DBG_GND",
        "x": 296.8,
        "y": 62.3
      },
      "swdio": {
        "label": "SWDIO",
        "x": 296.8,
        "y": 77.4
      }
    }
  },
  "mcu.raspberry_pi_pico": {
    "width": 309,
    "height": 125,
    "origWidth": 348,
    "origHeight": 141,
    "trim": {
      "x": 101,
      "y": 346,
      "w": 822,
      "h": 332,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vbus": {
        "label": "VBUS",
        "x": 15.2,
        "y": 9.2
      },
      "vsys": {
        "label": "VSYS",
        "x": 30.3,
        "y": 9.2
      },
      "gnd": {
        "label": "GND",
        "x": 45.3,
        "y": 9.2
      },
      "3v3_en": {
        "label": "3V3_EN",
        "x": 60.3,
        "y": 9.2
      },
      "3v3": {
        "label": "3V3",
        "x": 75.4,
        "y": 9.2
      },
      "adc_vref": {
        "label": "ADC_VREF",
        "x": 90.4,
        "y": 9.2
      },
      "gp28": {
        "label": "GP28",
        "x": 105.4,
        "y": 9.2
      },
      "agnd": {
        "label": "AGND",
        "x": 120.3,
        "y": 9.2
      },
      "gp27": {
        "label": "GP27",
        "x": 135.3,
        "y": 9.2
      },
      "gp26": {
        "label": "GP26",
        "x": 150.4,
        "y": 9.2
      },
      "run": {
        "label": "RUN",
        "x": 165.2,
        "y": 9.2
      },
      "gp22": {
        "label": "GP22",
        "x": 180.3,
        "y": 9.2
      },
      "gnd2": {
        "label": "GND2",
        "x": 195.3,
        "y": 9.2
      },
      "gp21": {
        "label": "GP21",
        "x": 210.3,
        "y": 9.2
      },
      "gp20": {
        "label": "GP20",
        "x": 225.4,
        "y": 9.2
      },
      "gp19": {
        "label": "GP19",
        "x": 240.4,
        "y": 9.2
      },
      "gp18": {
        "label": "GP18",
        "x": 255.4,
        "y": 9.2
      },
      "gnd3": {
        "label": "GND3",
        "x": 270.5,
        "y": 9.2
      },
      "gp17": {
        "label": "GP17",
        "x": 285.5,
        "y": 9.2
      },
      "gp16": {
        "label": "GP16",
        "x": 300.5,
        "y": 9.2
      },
      "gp0": {
        "label": "GP0",
        "x": 15.2,
        "y": 115.6
      },
      "gp1": {
        "label": "GP1",
        "x": 30.3,
        "y": 115.6
      },
      "gnd4": {
        "label": "GND4",
        "x": 45.3,
        "y": 115.6
      },
      "gp2": {
        "label": "GP2",
        "x": 60.3,
        "y": 115.6
      },
      "gp3": {
        "label": "GP3",
        "x": 75.4,
        "y": 115.6
      },
      "gp4": {
        "label": "GP4",
        "x": 90.4,
        "y": 115.6
      },
      "gp5": {
        "label": "GP5",
        "x": 105.4,
        "y": 115.6
      },
      "gnd5": {
        "label": "GND5",
        "x": 120.3,
        "y": 115.6
      },
      "gp6": {
        "label": "GP6",
        "x": 135.3,
        "y": 115.6
      },
      "gp7": {
        "label": "GP7",
        "x": 150.4,
        "y": 115.6
      },
      "gp8": {
        "label": "GP8",
        "x": 165.2,
        "y": 115.6
      },
      "gp9": {
        "label": "GP9",
        "x": 180.3,
        "y": 115.6
      },
      "gnd6": {
        "label": "GND6",
        "x": 195.3,
        "y": 115.6
      },
      "gp10": {
        "label": "GP10",
        "x": 210.3,
        "y": 115.6
      },
      "gp11": {
        "label": "GP11",
        "x": 225.4,
        "y": 115.6
      },
      "gp12": {
        "label": "GP12",
        "x": 240.4,
        "y": 115.6
      },
      "gp13": {
        "label": "GP13",
        "x": 255.4,
        "y": 115.6
      },
      "gnd7": {
        "label": "GND7",
        "x": 270.5,
        "y": 115.6
      },
      "gp14": {
        "label": "GP14",
        "x": 285.5,
        "y": 115.6
      },
      "gp15": {
        "label": "GP15",
        "x": 300.5,
        "y": 115.6
      },
      "swclk": {
        "label": "SWCLK",
        "x": 296.8,
        "y": 47.3
      },
      "dbg_gnd": {
        "label": "DBG_GND",
        "x": 296.8,
        "y": 62.3
      },
      "swdio": {
        "label": "SWDIO",
        "x": 296.8,
        "y": 77.4
      }
    }
  },
  "mcu.stm32": {
    "width": 321,
    "height": 136,
    "origWidth": 333,
    "origHeight": 141,
    "trim": {
      "x": 2,
      "y": 296,
      "w": 1020,
      "h": 432,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 21.2,
        "y": 8.2,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "gnd2": {
        "x": 36.3,
        "y": 8.2,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "3v3": {
        "x": 51.2,
        "y": 8.2,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "nrst": {
        "x": 66.3,
        "y": 8.2,
        "label": "NRST",
        "role": "control",
        "side": "top"
      },
      "pb11": {
        "x": 81.3,
        "y": 8.2,
        "label": "PB11",
        "role": "digital",
        "side": "top"
      },
      "pb10": {
        "x": 96.3,
        "y": 8.2,
        "label": "PB10",
        "role": "digital",
        "side": "top"
      },
      "pb1": {
        "x": 111.3,
        "y": 8.2,
        "label": "PB1",
        "role": "digital",
        "side": "top"
      },
      "pb0": {
        "x": 126.3,
        "y": 8.2,
        "label": "PB0",
        "role": "digital",
        "side": "top"
      },
      "pa7": {
        "x": 141.3,
        "y": 8.2,
        "label": "PA7",
        "role": "digital",
        "side": "top"
      },
      "pa6": {
        "x": 156.3,
        "y": 8.2,
        "label": "PA6",
        "role": "digital",
        "side": "top"
      },
      "pa5": {
        "x": 171.4,
        "y": 8.2,
        "label": "PA5",
        "role": "digital",
        "side": "top"
      },
      "pa4": {
        "x": 186.4,
        "y": 8.2,
        "label": "PA4",
        "role": "digital",
        "side": "top"
      },
      "pa3": {
        "x": 201.3,
        "y": 8.2,
        "label": "PA3",
        "role": "digital",
        "side": "top"
      },
      "pa2": {
        "x": 216.4,
        "y": 8.2,
        "label": "PA2",
        "role": "digital",
        "side": "top"
      },
      "pa1": {
        "x": 231.5,
        "y": 8.2,
        "label": "PA1",
        "role": "digital",
        "side": "top"
      },
      "pa0": {
        "x": 246.4,
        "y": 8.2,
        "label": "PA0",
        "role": "digital",
        "side": "top"
      },
      "pc15": {
        "x": 261.4,
        "y": 8.2,
        "label": "PC15",
        "role": "digital",
        "side": "top"
      },
      "pc14": {
        "x": 276.5,
        "y": 8.2,
        "label": "PC14",
        "role": "digital",
        "side": "top"
      },
      "pc13": {
        "x": 291.5,
        "y": 8.2,
        "label": "PC13",
        "role": "digital",
        "side": "top"
      },
      "vbat": {
        "x": 306.4,
        "y": 8.2,
        "label": "VBAT",
        "role": "power",
        "side": "top"
      },
      "pb12": {
        "x": 21.3,
        "y": 127.8,
        "label": "PB12",
        "role": "digital",
        "side": "bottom"
      },
      "pb13": {
        "x": 36.3,
        "y": 127.8,
        "label": "PB13",
        "role": "digital",
        "side": "bottom"
      },
      "pb14": {
        "x": 51.2,
        "y": 127.8,
        "label": "PB14",
        "role": "digital",
        "side": "bottom"
      },
      "pb15": {
        "x": 66.3,
        "y": 127.8,
        "label": "PB15",
        "role": "digital",
        "side": "bottom"
      },
      "pa8": {
        "x": 81.3,
        "y": 127.8,
        "label": "PA8",
        "role": "digital",
        "side": "bottom"
      },
      "pa9": {
        "x": 96.3,
        "y": 127.8,
        "label": "PA9",
        "role": "digital",
        "side": "bottom"
      },
      "pa10": {
        "x": 111.3,
        "y": 127.8,
        "label": "PA10",
        "role": "digital",
        "side": "bottom"
      },
      "pa11": {
        "x": 126.3,
        "y": 127.8,
        "label": "PA11",
        "role": "digital",
        "side": "bottom"
      },
      "pa12": {
        "x": 141.3,
        "y": 127.8,
        "label": "PA12",
        "role": "digital",
        "side": "bottom"
      },
      "pa15": {
        "x": 156.3,
        "y": 127.8,
        "label": "PA15",
        "role": "digital",
        "side": "bottom"
      },
      "pb3": {
        "x": 171.3,
        "y": 127.8,
        "label": "PB3",
        "role": "digital",
        "side": "bottom"
      },
      "pb4": {
        "x": 186.5,
        "y": 127.8,
        "label": "PB4",
        "role": "digital",
        "side": "bottom"
      },
      "pb5": {
        "x": 201.3,
        "y": 127.8,
        "label": "PB5",
        "role": "digital",
        "side": "bottom"
      },
      "pb6": {
        "x": 216.4,
        "y": 127.8,
        "label": "PB6",
        "role": "digital",
        "side": "bottom"
      },
      "pb7": {
        "x": 231.5,
        "y": 127.8,
        "label": "PB7",
        "role": "digital",
        "side": "bottom"
      },
      "pb8": {
        "x": 246.4,
        "y": 127.8,
        "label": "PB8",
        "role": "digital",
        "side": "bottom"
      },
      "pb9": {
        "x": 261.4,
        "y": 127.8,
        "label": "PB9",
        "role": "digital",
        "side": "bottom"
      },
      "5v": {
        "x": 276.5,
        "y": 127.8,
        "label": "5V",
        "role": "power",
        "side": "bottom"
      },
      "gnd3": {
        "x": 291.5,
        "y": 127.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "3v3_2": {
        "x": 306.4,
        "y": 127.8,
        "label": "3V3",
        "role": "power",
        "side": "bottom"
      }
    }
  },
  "mcu.stm32_bluepill": {
    "width": 321,
    "height": 136,
    "origWidth": 333,
    "origHeight": 141,
    "trim": {
      "x": 2,
      "y": 296,
      "w": 1020,
      "h": 432,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 21.2,
        "y": 8.2,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "gnd2": {
        "x": 36.3,
        "y": 8.2,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "3v3": {
        "x": 51.2,
        "y": 8.2,
        "label": "3V3",
        "role": "power",
        "side": "top"
      },
      "nrst": {
        "x": 66.3,
        "y": 8.2,
        "label": "NRST",
        "role": "control",
        "side": "top"
      },
      "pb11": {
        "x": 81.3,
        "y": 8.2,
        "label": "PB11",
        "role": "digital",
        "side": "top"
      },
      "pb10": {
        "x": 96.3,
        "y": 8.2,
        "label": "PB10",
        "role": "digital",
        "side": "top"
      },
      "pb1": {
        "x": 111.3,
        "y": 8.2,
        "label": "PB1",
        "role": "digital",
        "side": "top"
      },
      "pb0": {
        "x": 126.3,
        "y": 8.2,
        "label": "PB0",
        "role": "digital",
        "side": "top"
      },
      "pa7": {
        "x": 141.3,
        "y": 8.2,
        "label": "PA7",
        "role": "digital",
        "side": "top"
      },
      "pa6": {
        "x": 156.3,
        "y": 8.2,
        "label": "PA6",
        "role": "digital",
        "side": "top"
      },
      "pa5": {
        "x": 171.4,
        "y": 8.2,
        "label": "PA5",
        "role": "digital",
        "side": "top"
      },
      "pa4": {
        "x": 186.4,
        "y": 8.2,
        "label": "PA4",
        "role": "digital",
        "side": "top"
      },
      "pa3": {
        "x": 201.3,
        "y": 8.2,
        "label": "PA3",
        "role": "digital",
        "side": "top"
      },
      "pa2": {
        "x": 216.4,
        "y": 8.2,
        "label": "PA2",
        "role": "digital",
        "side": "top"
      },
      "pa1": {
        "x": 231.5,
        "y": 8.2,
        "label": "PA1",
        "role": "digital",
        "side": "top"
      },
      "pa0": {
        "x": 246.4,
        "y": 8.2,
        "label": "PA0",
        "role": "digital",
        "side": "top"
      },
      "pc15": {
        "x": 261.4,
        "y": 8.2,
        "label": "PC15",
        "role": "digital",
        "side": "top"
      },
      "pc14": {
        "x": 276.5,
        "y": 8.2,
        "label": "PC14",
        "role": "digital",
        "side": "top"
      },
      "pc13": {
        "x": 291.5,
        "y": 8.2,
        "label": "PC13",
        "role": "digital",
        "side": "top"
      },
      "vbat": {
        "x": 306.4,
        "y": 8.2,
        "label": "VBAT",
        "role": "power",
        "side": "top"
      },
      "pb12": {
        "x": 21.3,
        "y": 127.8,
        "label": "PB12",
        "role": "digital",
        "side": "bottom"
      },
      "pb13": {
        "x": 36.3,
        "y": 127.8,
        "label": "PB13",
        "role": "digital",
        "side": "bottom"
      },
      "pb14": {
        "x": 51.2,
        "y": 127.8,
        "label": "PB14",
        "role": "digital",
        "side": "bottom"
      },
      "pb15": {
        "x": 66.3,
        "y": 127.8,
        "label": "PB15",
        "role": "digital",
        "side": "bottom"
      },
      "pa8": {
        "x": 81.3,
        "y": 127.8,
        "label": "PA8",
        "role": "digital",
        "side": "bottom"
      },
      "pa9": {
        "x": 96.3,
        "y": 127.8,
        "label": "PA9",
        "role": "digital",
        "side": "bottom"
      },
      "pa10": {
        "x": 111.3,
        "y": 127.8,
        "label": "PA10",
        "role": "digital",
        "side": "bottom"
      },
      "pa11": {
        "x": 126.3,
        "y": 127.8,
        "label": "PA11",
        "role": "digital",
        "side": "bottom"
      },
      "pa12": {
        "x": 141.3,
        "y": 127.8,
        "label": "PA12",
        "role": "digital",
        "side": "bottom"
      },
      "pa15": {
        "x": 156.3,
        "y": 127.8,
        "label": "PA15",
        "role": "digital",
        "side": "bottom"
      },
      "pb3": {
        "x": 171.3,
        "y": 127.8,
        "label": "PB3",
        "role": "digital",
        "side": "bottom"
      },
      "pb4": {
        "x": 186.5,
        "y": 127.8,
        "label": "PB4",
        "role": "digital",
        "side": "bottom"
      },
      "pb5": {
        "x": 201.3,
        "y": 127.8,
        "label": "PB5",
        "role": "digital",
        "side": "bottom"
      },
      "pb6": {
        "x": 216.4,
        "y": 127.8,
        "label": "PB6",
        "role": "digital",
        "side": "bottom"
      },
      "pb7": {
        "x": 231.5,
        "y": 127.8,
        "label": "PB7",
        "role": "digital",
        "side": "bottom"
      },
      "pb8": {
        "x": 246.4,
        "y": 127.8,
        "label": "PB8",
        "role": "digital",
        "side": "bottom"
      },
      "pb9": {
        "x": 261.4,
        "y": 127.8,
        "label": "PB9",
        "role": "digital",
        "side": "bottom"
      },
      "5v": {
        "x": 276.5,
        "y": 127.8,
        "label": "5V",
        "role": "power",
        "side": "bottom"
      },
      "gnd3": {
        "x": 291.5,
        "y": 127.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "3v3_2": {
        "x": 306.4,
        "y": 127.8,
        "label": "3V3",
        "role": "power",
        "side": "bottom"
      }
    }
  },
  "mechanical.damper": {
    "width": 150,
    "height": 80,
    "origWidth": 150,
    "origHeight": 80,
    "trim": null,
    "ports": {
      "a": {
        "x": 8,
        "y": 40,
        "label": "A"
      },
      "b": {
        "x": 142,
        "y": 40,
        "label": "B"
      }
    }
  },
  "mechanical.mass": {
    "width": 110,
    "height": 90,
    "origWidth": 110,
    "origHeight": 90,
    "trim": null,
    "ports": {
      "a": {
        "x": 8,
        "y": 45,
        "label": "A"
      },
      "b": {
        "x": 102,
        "y": 45,
        "label": "B"
      }
    }
  },
  "mechanical.spring": {
    "width": 150,
    "height": 80,
    "origWidth": 150,
    "origHeight": 80,
    "trim": null,
    "ports": {
      "a": {
        "x": 8,
        "y": 40,
        "label": "A"
      },
      "b": {
        "x": 142,
        "y": 40,
        "label": "B"
      }
    }
  },
  "memory.ram": {
    "width": 218,
    "height": 100,
    "origWidth": 168,
    "origHeight": 77,
    "trim": {
      "x": 2,
      "y": 277,
      "w": 1020,
      "h": 470,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 11.3,
        "y": 4,
        "label": "VCC",
        "role": "power",
        "side": "top"
      },
      "we": {
        "x": 26.3,
        "y": 4,
        "label": "WE",
        "role": "control",
        "side": "top"
      },
      "a13": {
        "x": 41.2,
        "y": 4,
        "label": "A13",
        "role": "input",
        "side": "top"
      },
      "a8": {
        "x": 56.4,
        "y": 4,
        "label": "A8",
        "role": "input",
        "side": "top"
      },
      "a9": {
        "x": 71.4,
        "y": 4,
        "label": "A9",
        "role": "input",
        "side": "top"
      },
      "a11": {
        "x": 86.4,
        "y": 4,
        "label": "A11",
        "role": "input",
        "side": "top"
      },
      "oe": {
        "x": 101.3,
        "y": 4,
        "label": "OE",
        "role": "control",
        "side": "top"
      },
      "a10": {
        "x": 116.5,
        "y": 4,
        "label": "A10",
        "role": "input",
        "side": "top"
      },
      "cs": {
        "x": 131.4,
        "y": 4,
        "label": "CS",
        "role": "control",
        "side": "top"
      },
      "io7": {
        "x": 146.4,
        "y": 4,
        "label": "IO7",
        "role": "bidirectional",
        "side": "top"
      },
      "io6": {
        "x": 161.5,
        "y": 4,
        "label": "IO6",
        "role": "bidirectional",
        "side": "top"
      },
      "io5": {
        "x": 176.5,
        "y": 4,
        "label": "IO5",
        "role": "bidirectional",
        "side": "top"
      },
      "io4": {
        "x": 191.5,
        "y": 4,
        "label": "IO4",
        "role": "bidirectional",
        "side": "top"
      },
      "io3": {
        "x": 206.4,
        "y": 4,
        "label": "IO3",
        "role": "bidirectional",
        "side": "top"
      },
      "a14": {
        "x": 10.5,
        "y": 96,
        "label": "A14",
        "role": "input",
        "side": "bottom"
      },
      "a12": {
        "x": 26.4,
        "y": 96,
        "label": "A12",
        "role": "input",
        "side": "bottom"
      },
      "a7": {
        "x": 40.4,
        "y": 96,
        "label": "A7",
        "role": "input",
        "side": "bottom"
      },
      "a6": {
        "x": 56.5,
        "y": 96,
        "label": "A6",
        "role": "input",
        "side": "bottom"
      },
      "a5": {
        "x": 72,
        "y": 96,
        "label": "A5",
        "role": "input",
        "side": "bottom"
      },
      "a4": {
        "x": 86.4,
        "y": 96,
        "label": "A4",
        "role": "input",
        "side": "bottom"
      },
      "a3": {
        "x": 100.5,
        "y": 96,
        "label": "A3",
        "role": "input",
        "side": "bottom"
      },
      "a2": {
        "x": 116.5,
        "y": 96,
        "label": "A2",
        "role": "input",
        "side": "bottom"
      },
      "a1": {
        "x": 131.3,
        "y": 96,
        "label": "A1",
        "role": "input",
        "side": "bottom"
      },
      "addr": {
        "x": 146.4,
        "y": 96,
        "label": "A0/ADDR",
        "role": "input",
        "side": "bottom"
      },
      "data": {
        "x": 161,
        "y": 96,
        "label": "IO0/DATA",
        "role": "bidirectional",
        "side": "bottom"
      },
      "io1": {
        "x": 176.2,
        "y": 96,
        "label": "IO1",
        "role": "bidirectional",
        "side": "bottom"
      },
      "io2": {
        "x": 190.8,
        "y": 96,
        "label": "IO2",
        "role": "bidirectional",
        "side": "bottom"
      },
      "gnd": {
        "x": 206.7,
        "y": 96,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "passive.capacitor": {
    "width": 42,
    "height": 144,
    "origWidth": 53,
    "origHeight": 181,
    "trim": {
      "x": 392,
      "y": 101,
      "w": 240,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 4.7,
        "y": 139.7,
        "label": "A"
      },
      "b": {
        "x": 37.1,
        "y": 139.7,
        "label": "B"
      }
    }
  },
  "passive.ceramic_capacitor": {
    "width": 42,
    "height": 144,
    "origWidth": 53,
    "origHeight": 181,
    "trim": {
      "x": 392,
      "y": 101,
      "w": 240,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 4.7,
        "y": 139.7,
        "label": "A"
      },
      "b": {
        "x": 37.1,
        "y": 139.7,
        "label": "B"
      }
    }
  },
  "passive.electrolytic_capacitor": {
    "width": 36,
    "height": 152,
    "origWidth": 55,
    "origHeight": 231,
    "trim": {
      "x": 415,
      "y": 101,
      "w": 194,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 24.9,
        "y": 149.7,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 10.9,
        "y": 129.2,
        "label": "NEGATIVE"
      }
    }
  },
  "passive.inductor": {
    "width": 150,
    "height": 30,
    "origWidth": 211,
    "origHeight": 43,
    "trim": {
      "x": 101,
      "y": 429,
      "w": 822,
      "h": 166,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 2,
        "y": 15,
        "label": "A"
      },
      "b": {
        "x": 148,
        "y": 15,
        "label": "B"
      }
    }
  },
  "passive.potentiometer": {
    "width": 68,
    "height": 140,
    "origWidth": 85,
    "origHeight": 175,
    "trim": {
      "x": 313,
      "y": 101,
      "w": 398,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 12.8,
        "y": 133,
        "label": "1"
      },
      "2": {
        "x": 33.9,
        "y": 133,
        "label": "2"
      },
      "3": {
        "x": 55,
        "y": 133,
        "label": "3"
      }
    }
  },
  "passive.resistor": {
    "width": 150,
    "height": 18,
    "origWidth": 272,
    "origHeight": 30,
    "trim": {
      "x": 101,
      "y": 467,
      "w": 822,
      "h": 90,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 2,
        "y": 9,
        "label": "1"
      },
      "2": {
        "x": 148,
        "y": 9,
        "label": "2"
      }
    }
  },
  "passive.transformer": {
    "width": 164,
    "height": 74,
    "origWidth": 186,
    "origHeight": 84,
    "trim": {
      "x": 2,
      "y": 282,
      "w": 1020,
      "h": 460,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "p1": {
        "x": 3.3,
        "y": 24.9,
        "label": "P1"
      },
      "p2": {
        "x": 3.3,
        "y": 48.9,
        "label": "P2"
      },
      "s1": {
        "x": 160.7,
        "y": 24.9,
        "label": "S1"
      },
      "s2": {
        "x": 160.7,
        "y": 48.9,
        "label": "S2"
      }
    }
  },
  "reference.electrical_ground": {
    "width": 51,
    "height": 120,
    "origWidth": 51,
    "origHeight": 120,
    "trim": {
      "x": 295,
      "y": 2,
      "w": 434,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 25.4,
        "y": 3.6,
        "label": "GND"
      }
    }
  },
  "rf.antenna": {
    "width": 136,
    "height": 18,
    "origWidth": 272,
    "origHeight": 36,
    "trim": {
      "x": 2,
      "y": 445,
      "w": 1020,
      "h": 134,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "signal": {
        "x": 2.7,
        "y": 9,
        "label": "SIGNAL"
      },
      "gnd": {
        "x": 19,
        "y": 15.3,
        "label": "GND"
      }
    }
  },
  "semiconductor.bjt_npn": {
    "width": 42,
    "height": 157,
    "origWidth": 58,
    "origHeight": 216,
    "trim": {
      "x": 402,
      "y": 101,
      "w": 220,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "collector": {
        "x": 9.8,
        "y": 149.2,
        "label": "COLLECTOR"
      },
      "base": {
        "x": 20.8,
        "y": 149.2,
        "label": "BASE"
      },
      "emitter": {
        "x": 32.1,
        "y": 149.2,
        "label": "EMITTER"
      }
    }
  },
  "semiconductor.bjt_pnp": {
    "width": 41,
    "height": 157,
    "origWidth": 41,
    "origHeight": 157,
    "trim": {
      "x": 404,
      "y": 102,
      "w": 216,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "collector": {
        "x": 9.6,
        "y": 155.3,
        "label": "COLLECTOR"
      },
      "base": {
        "x": 20.4,
        "y": 155.3,
        "label": "BASE"
      },
      "emitter": {
        "x": 31.2,
        "y": 155.3,
        "label": "EMITTER"
      }
    }
  },
  "semiconductor.diode": {
    "width": 150,
    "height": 20,
    "origWidth": 255,
    "origHeight": 32,
    "trim": {
      "x": 101,
      "y": 461,
      "w": 822,
      "h": 102,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "anode": {
        "x": 2,
        "y": 10,
        "label": "ANODE"
      },
      "cathode": {
        "x": 148,
        "y": 10,
        "label": "CATHODE"
      }
    }
  },
  "semiconductor.led": {
    "width": 30,
    "height": 165,
    "origWidth": 45,
    "origHeight": 250,
    "trim": {
      "x": 437,
      "y": 101,
      "w": 149,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "anode": {
        "x": 20.6,
        "y": 162.5,
        "label": "ANODE"
      },
      "cathode": {
        "x": 7,
        "y": 147.7,
        "label": "CATHODE"
      }
    }
  },
  "semiconductor.mosfet_n": {
    "width": 52,
    "height": 147,
    "origWidth": 71,
    "origHeight": 200,
    "trim": {
      "x": 332,
      "y": 2,
      "w": 360,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gate": {
        "x": 13.1,
        "y": 139.7,
        "label": "GATE"
      },
      "drain": {
        "x": 25.9,
        "y": 139.7,
        "label": "DRAIN"
      },
      "source": {
        "x": 38.8,
        "y": 139.7,
        "label": "SOURCE"
      }
    }
  },
  "semiconductor.mosfet_p": {
    "width": 52,
    "height": 147,
    "origWidth": 71,
    "origHeight": 200,
    "trim": {
      "x": 332,
      "y": 2,
      "w": 360,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gate": {
        "x": 13.1,
        "y": 139.7,
        "label": "GATE"
      },
      "drain": {
        "x": 25.9,
        "y": 139.7,
        "label": "DRAIN"
      },
      "source": {
        "x": 38.8,
        "y": 139.7,
        "label": "SOURCE"
      }
    }
  },
  "semiconductor.opamp_ideal": {
    "width": 55,
    "height": 55,
    "origWidth": 76,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 3,
      "w": 1020,
      "h": 1018,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "nc": {
        "x": 4.9,
        "y": 2.8,
        "label": "NC",
        "role": "nc",
        "side": "top"
      },
      "positive_supply": {
        "x": 20,
        "y": 2.8,
        "label": "V+",
        "role": "power",
        "side": "top"
      },
      "output": {
        "x": 35,
        "y": 2.8,
        "label": "OUT",
        "role": "analog",
        "side": "top"
      },
      "offset_n2": {
        "x": 50,
        "y": 2.8,
        "label": "OFFSET_N2",
        "role": "analog",
        "side": "top"
      },
      "offset_n1": {
        "x": 4.9,
        "y": 52.3,
        "label": "OFFSET_N1",
        "role": "analog",
        "side": "bottom"
      },
      "inverting": {
        "x": 20,
        "y": 52.3,
        "label": "IN-",
        "role": "analog",
        "side": "bottom"
      },
      "non_inverting": {
        "x": 35,
        "y": 52.3,
        "label": "IN+",
        "role": "analog",
        "side": "bottom"
      },
      "negative_supply": {
        "x": 50,
        "y": 52.3,
        "label": "V-",
        "role": "power",
        "side": "bottom"
      }
    }
  },
  "sensor.analog": {
    "width": 114,
    "height": 83,
    "origWidth": 114,
    "origHeight": 83,
    "trim": {
      "x": 2,
      "y": 141,
      "w": 1020,
      "h": 742,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "out": {
        "x": 43.8,
        "y": 75.5,
        "label": "OUT (S)",
        "role": "analog",
        "side": "bottom"
      },
      "vcc": {
        "x": 56.9,
        "y": 75.5,
        "label": "VCC (+)",
        "role": "power",
        "side": "bottom"
      },
      "gnd": {
        "x": 70.1,
        "y": 75.5,
        "label": "GND (-)",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "sensor.dht22": {
    "width": 56,
    "height": 142,
    "origWidth": 66,
    "origHeight": 167,
    "trim": {
      "x": 8,
      "y": 23,
      "w": 324,
      "h": 822,
      "imgW": 340,
      "imgH": 868
    },
    "ports": {
      "vcc": {
        "x": 13.9,
        "y": 133.5,
        "label": "VCC"
      },
      "data": {
        "x": 23.2,
        "y": 133.5,
        "label": "DATA"
      },
      "nc": {
        "x": 32.6,
        "y": 133.5,
        "label": "NC"
      },
      "gnd": {
        "x": 41.9,
        "y": 133.5,
        "label": "GND"
      }
    }
  },
  "sensor.distance": {
    "width": 167,
    "height": 76,
    "origWidth": 167,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 279,
      "w": 1020,
      "h": 466,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 69.3,
        "y": 69.9,
        "label": "VCC"
      },
      "trig": {
        "x": 78.7,
        "y": 69.9,
        "label": "TRIG"
      },
      "echo": {
        "x": 88.1,
        "y": 69.9,
        "label": "ECHO"
      },
      "gnd": {
        "x": 97.6,
        "y": 69.9,
        "label": "GND"
      }
    }
  },
  "sensor.encoder": {
    "width": 120,
    "height": 105,
    "origWidth": 120,
    "origHeight": 105,
    "trim": {
      "x": 23,
      "y": 20,
      "w": 822,
      "h": 720,
      "imgW": 868,
      "imgH": 760
    },
    "ports": {
      "clk": {
        "x": 40.9,
        "y": 96.6,
        "label": "CLK"
      },
      "dt": {
        "x": 50.4,
        "y": 96.6,
        "label": "DT"
      },
      "sw": {
        "x": 59.9,
        "y": 96.6,
        "label": "SW"
      },
      "vcc": {
        "x": 69.4,
        "y": 96.6,
        "label": "VCC"
      },
      "gnd": {
        "x": 78.9,
        "y": 96.6,
        "label": "GND"
      }
    }
  },
  "sensor.flex": {
    "width": 22,
    "height": 180,
    "origWidth": 32,
    "origHeight": 317,
    "trim": {
      "x": 1,
      "y": 23,
      "w": 82,
      "h": 822,
      "imgW": 84,
      "imgH": 868
    },
    "ports": {
      "1": {
        "x": 6.6,
        "y": 174.6,
        "label": "1"
      },
      "2": {
        "x": 15.2,
        "y": 174.6,
        "label": "2"
      }
    }
  },
  "sensor.force_fsr": {
    "width": 46,
    "height": 149,
    "origWidth": 58,
    "origHeight": 187,
    "trim": {
      "x": 6,
      "y": 23,
      "w": 254,
      "h": 822,
      "imgW": 266,
      "imgH": 868
    },
    "ports": {
      "1": {
        "x": 19.7,
        "y": 144.5,
        "label": "1"
      },
      "2": {
        "x": 26.1,
        "y": 144.5,
        "label": "2"
      }
    }
  },
  "sensor.gas_mq2": {
    "width": 95,
    "height": 112,
    "origWidth": 95,
    "origHeight": 112,
    "trim": {
      "x": 19,
      "y": 23,
      "w": 692,
      "h": 822,
      "imgW": 730,
      "imgH": 868
    },
    "ports": {
      "vcc": {
        "x": 36.1,
        "y": 107.2,
        "label": "VCC"
      },
      "gnd": {
        "x": 43.7,
        "y": 107.2,
        "label": "GND"
      },
      "do": {
        "x": 51.2,
        "y": 107.2,
        "label": "DO"
      },
      "ao": {
        "x": 58.6,
        "y": 107.2,
        "label": "AO"
      }
    }
  },
  "sensor.ir_receiver": {
    "width": 44,
    "height": 156,
    "origWidth": 53,
    "origHeight": 188,
    "trim": {
      "x": 5,
      "y": 23,
      "w": 232,
      "h": 822,
      "imgW": 242,
      "imgH": 868
    },
    "ports": {
      "out": {
        "x": 3.5,
        "y": 148.2,
        "label": "OUT"
      },
      "gnd": {
        "x": 21.9,
        "y": 148.2,
        "label": "GND"
      },
      "vcc": {
        "x": 40.3,
        "y": 148.2,
        "label": "VCC"
      }
    }
  },
  "sensor.ldr": {
    "width": 40,
    "height": 150,
    "origWidth": 54,
    "origHeight": 203,
    "trim": {
      "x": 376,
      "y": 2,
      "w": 272,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 8.3,
        "y": 145.5,
        "label": "1"
      },
      "2": {
        "x": 31.5,
        "y": 145.5,
        "label": "2"
      }
    }
  },
  "sensor.light": {
    "width": 122,
    "height": 77,
    "origWidth": 122,
    "origHeight": 77,
    "trim": {
      "x": 2,
      "y": 193,
      "w": 1020,
      "h": 638,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "out": {
        "x": 45.5,
        "y": 67.5,
        "label": "OUT (S)",
        "role": "analog",
        "side": "bottom"
      },
      "vcc": {
        "x": 60.9,
        "y": 67.5,
        "label": "VCC (+)",
        "role": "power",
        "side": "bottom"
      },
      "gnd": {
        "x": 76.4,
        "y": 67.5,
        "label": "GND (-)",
        "role": "ground",
        "side": "bottom"
      }
    }
  },
  "sensor.mpu6050": {
    "width": 127,
    "height": 104,
    "origWidth": 127,
    "origHeight": 104,
    "trim": {
      "x": 23,
      "y": 19,
      "w": 822,
      "h": 670,
      "imgW": 868,
      "imgH": 708
    },
    "ports": {
      "vcc": {
        "label": "VCC",
        "x": 33.4,
        "y": 93.8
      },
      "gnd": {
        "label": "GND",
        "x": 48.4,
        "y": 93.8
      },
      "scl": {
        "label": "SCL",
        "x": 63.4,
        "y": 93.8
      },
      "sda": {
        "label": "SDA",
        "x": 78.4,
        "y": 93.8
      },
      "int": {
        "label": "INT",
        "x": 93.3,
        "y": 93.8
      }
    }
  },
  "sensor.ntc_thermistor": {
    "width": 32,
    "height": 165,
    "origWidth": 46,
    "origHeight": 238,
    "trim": {
      "x": 413,
      "y": 2,
      "w": 198,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 9.9,
        "y": 160,
        "label": "1"
      },
      "2": {
        "x": 21.9,
        "y": 160,
        "label": "2"
      }
    }
  },
  "sensor.photodiode": {
    "width": 30,
    "height": 165,
    "origWidth": 45,
    "origHeight": 246,
    "trim": {
      "x": 419,
      "y": 2,
      "w": 185,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "anode": {
        "x": 20.8,
        "y": 162.5,
        "label": "ANODE"
      },
      "cathode": {
        "x": 7,
        "y": 147.7,
        "label": "CATHODE"
      }
    }
  },
  "sensor.photoresistor": {
    "width": 40,
    "height": 150,
    "origWidth": 54,
    "origHeight": 203,
    "trim": {
      "x": 376,
      "y": 2,
      "w": 272,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 8.3,
        "y": 145.5,
        "label": "1"
      },
      "2": {
        "x": 31.5,
        "y": 145.5,
        "label": "2"
      }
    }
  },
  "sensor.pir_hcsr501": {
    "width": 102,
    "height": 114,
    "origWidth": 102,
    "origHeight": 114,
    "trim": {
      "x": 20,
      "y": 23,
      "w": 730,
      "h": 822,
      "imgW": 770,
      "imgH": 868
    },
    "ports": {
      "vcc": {
        "x": 42.8,
        "y": 107.4,
        "label": "VCC"
      },
      "out": {
        "x": 50.9,
        "y": 107.4,
        "label": "OUT"
      },
      "gnd": {
        "x": 59,
        "y": 107.4,
        "label": "GND"
      }
    }
  },
  "sensor.soil_moisture": {
    "width": 52,
    "height": 152,
    "origWidth": 52,
    "origHeight": 152,
    "trim": {
      "x": 7,
      "y": 23,
      "w": 282,
      "h": 822,
      "imgW": 296,
      "imgH": 868
    },
    "ports": {
      "vcc": {
        "x": 17.2,
        "y": 6.1,
        "label": "VCC",
        "role": "power",
        "side": "top"
      },
      "gnd": {
        "x": 23,
        "y": 6.1,
        "label": "GND",
        "role": "ground",
        "side": "top"
      },
      "do": {
        "x": 28.8,
        "y": 6.1,
        "label": "DO",
        "role": "digital",
        "side": "top"
      },
      "out": {
        "x": 34.6,
        "y": 6.1,
        "label": "AO",
        "role": "analog",
        "side": "top"
      }
    }
  },
  "sensor.temperature": {
    "width": 42,
    "height": 158,
    "origWidth": 59,
    "origHeight": 223,
    "trim": {
      "x": 376,
      "y": 2,
      "w": 272,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 10,
        "y": 150.1,
        "label": "VCC"
      },
      "out": {
        "x": 20.9,
        "y": 150.1,
        "label": "OUT"
      },
      "gnd": {
        "x": 31.9,
        "y": 150.1,
        "label": "GND"
      }
    }
  },
  "sensor.thermistor": {
    "width": 32,
    "height": 165,
    "origWidth": 46,
    "origHeight": 238,
    "trim": {
      "x": 413,
      "y": 2,
      "w": 198,
      "h": 1020,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 9.9,
        "y": 160,
        "label": "1"
      },
      "2": {
        "x": 21.9,
        "y": 160,
        "label": "2"
      }
    }
  },
  "sensor.ultrasonic_hcsr04": {
    "width": 167,
    "height": 76,
    "origWidth": 167,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 279,
      "w": 1020,
      "h": 466,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 69.3,
        "y": 69.9,
        "label": "VCC"
      },
      "trig": {
        "x": 78.7,
        "y": 69.9,
        "label": "TRIG"
      },
      "echo": {
        "x": 88.1,
        "y": 69.9,
        "label": "ECHO"
      },
      "gnd": {
        "x": 97.6,
        "y": 69.9,
        "label": "GND"
      }
    }
  },
  "source.battery_9v": {
    "width": 78,
    "height": 157,
    "origWidth": 78,
    "origHeight": 157,
    "trim": {
      "x": 11,
      "y": 23,
      "w": 410,
      "h": 822,
      "imgW": 432,
      "imgH": 868
    },
    "ports": {
      "negative": {
        "x": 19.8,
        "y": 6.3,
        "label": "NEGATIVE"
      },
      "positive": {
        "x": 58,
        "y": 6.3,
        "label": "POSITIVE"
      }
    }
  },
  "source.clock": {
    "width": 104,
    "height": 84,
    "origWidth": 104,
    "origHeight": 84,
    "trim": {
      "x": 2,
      "y": 99,
      "w": 1020,
      "h": 826,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "en": {
        "x": 13.9,
        "y": 4.2,
        "label": "EN",
        "role": "control",
        "side": "top"
      },
      "vcc": {
        "x": 90,
        "y": 4.2,
        "label": "VCC",
        "role": "power",
        "side": "top"
      },
      "gnd": {
        "x": 13.9,
        "y": 79.8,
        "label": "GND",
        "role": "ground",
        "side": "bottom"
      },
      "out": {
        "x": 90,
        "y": 79.8,
        "label": "OUT",
        "role": "clock",
        "side": "bottom"
      }
    }
  },
  "source.current_ideal": {
    "width": 127,
    "height": 82,
    "origWidth": 127,
    "origHeight": 82,
    "trim": {
      "x": 101,
      "y": 246,
      "w": 822,
      "h": 532,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 88.1,
        "y": 37.8,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 113,
        "y": 37.8,
        "label": "NEGATIVE"
      }
    }
  },
  "source.dc_battery_9v": {
    "width": 78,
    "height": 157,
    "origWidth": 78,
    "origHeight": 157,
    "trim": {
      "x": 11,
      "y": 23,
      "w": 410,
      "h": 822,
      "imgW": 432,
      "imgH": 868
    },
    "ports": {
      "negative": {
        "x": 19.8,
        "y": 6.3,
        "label": "NEGATIVE"
      },
      "positive": {
        "x": 58,
        "y": 6.3,
        "label": "POSITIVE"
      }
    }
  },
  "source.dc_supply": {
    "width": 127,
    "height": 82,
    "origWidth": 127,
    "origHeight": 82,
    "trim": {
      "x": 101,
      "y": 246,
      "w": 822,
      "h": 532,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 88.1,
        "y": 37.8,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 113,
        "y": 37.8,
        "label": "NEGATIVE"
      }
    }
  },
  "source.force": {
    "width": 150,
    "height": 24,
    "origWidth": 246,
    "origHeight": 39,
    "trim": {
      "x": 2,
      "y": 432,
      "w": 1020,
      "h": 160,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 3,
        "y": 8.5,
        "label": "A"
      },
      "b": {
        "x": 3,
        "y": 15.3,
        "label": "B"
      }
    }
  },
  "source.solar_panel": {
    "width": 130,
    "height": 124,
    "origWidth": 130,
    "origHeight": 124,
    "trim": {
      "x": 23,
      "y": 22,
      "w": 822,
      "h": 786,
      "imgW": 868,
      "imgH": 830
    },
    "ports": {
      "positive": {
        "x": 54.8,
        "y": 119,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 75,
        "y": 119,
        "label": "NEGATIVE"
      }
    }
  },
  "source.voltage_ideal": {
    "width": 127,
    "height": 82,
    "origWidth": 127,
    "origHeight": 82,
    "trim": {
      "x": 101,
      "y": 246,
      "w": 822,
      "h": 532,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 88.1,
        "y": 37.8,
        "label": "POSITIVE"
      },
      "negative": {
        "x": 113,
        "y": 37.8,
        "label": "NEGATIVE"
      }
    }
  },
  "switch.dip_4": {
    "width": 97,
    "height": 83,
    "origWidth": 97,
    "origHeight": 83,
    "trim": {
      "x": 23,
      "y": 19,
      "w": 822,
      "h": 698,
      "imgW": 868,
      "imgH": 736
    },
    "ports": {
      "a1": {
        "x": 14.6,
        "y": 4.2,
        "label": "A1"
      },
      "a2": {
        "x": 37.2,
        "y": 4.2,
        "label": "A2"
      },
      "a3": {
        "x": 59.7,
        "y": 4.2,
        "label": "A3"
      },
      "a4": {
        "x": 82.2,
        "y": 4.2,
        "label": "A4"
      },
      "b1": {
        "x": 14.7,
        "y": 78.9,
        "label": "B1"
      },
      "b2": {
        "x": 37.2,
        "y": 78.9,
        "label": "B2"
      },
      "b3": {
        "x": 59.8,
        "y": 78.9,
        "label": "B3"
      },
      "b4": {
        "x": 82.2,
        "y": 78.9,
        "label": "B4"
      }
    }
  },
  "switch.keypad_4x4": {
    "width": 116,
    "height": 175,
    "origWidth": 116,
    "origHeight": 175,
    "trim": {
      "x": 15,
      "y": 23,
      "w": 544,
      "h": 822,
      "imgW": 574,
      "imgH": 868
    },
    "ports": {
      "r1": { "x": 43.1, "y": 170.3, "label": "R1" },
      "r2": { "x": 46.9, "y": 170.3, "label": "R2" },
      "r3": { "x": 51.1, "y": 170.3, "label": "R3" },
      "r4": { "x": 55.7, "y": 170.3, "label": "R4" },
      "c1": { "x": 60, "y": 170.3, "label": "C1" },
      "c2": { "x": 63.7, "y": 170.3, "label": "C2" },
      "c3": { "x": 68.3, "y": 170.3, "label": "C3" },
      "c4": { "x": 73.7, "y": 170.6, "label": "C4" }
    }
  },
  "switch.push_button_no": {
    "width": 116,
    "height": 66,
    "origWidth": 127,
    "origHeight": 72,
    "trim": {
      "x": 101,
      "y": 278,
      "w": 822,
      "h": 468,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 13.9,
        "y": 8.6,
        "label": "A"
      },
      "b": {
        "x": 102.1,
        "y": 8.6,
        "label": "B"
      },
      "a2": {
        "x": 13.9,
        "y": 57.4,
        "label": "A2"
      },
      "b2": {
        "x": 102.1,
        "y": 57.4,
        "label": "B2"
      }
    }
  },
  "switch.pushbutton": {
    "width": 116,
    "height": 66,
    "origWidth": 127,
    "origHeight": 72,
    "trim": {
      "x": 101,
      "y": 278,
      "w": 822,
      "h": 468,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 13.9,
        "y": 8.6,
        "label": "A"
      },
      "b": {
        "x": 102.1,
        "y": 8.6,
        "label": "B"
      },
      "a2": {
        "x": 13.9,
        "y": 57.4,
        "label": "A2"
      },
      "b2": {
        "x": 102.1,
        "y": 57.4,
        "label": "B2"
      }
    }
  },
  "switch.relay_5v": {
    "width": 153,
    "height": 80,
    "origWidth": 153,
    "origHeight": 80,
    "trim": {
      "x": 23,
      "y": 11,
      "w": 822,
      "h": 428,
      "imgW": 868,
      "imgH": 450
    },
    "ports": {
      "vcc": {
        "x": 148.4,
        "y": 22.4,
        "label": "VCC"
      },
      "gnd": {
        "x": 148.4,
        "y": 40,
        "label": "GND"
      },
      "in": {
        "x": 148.4,
        "y": 57.6,
        "label": "IN"
      },
      "no": {
        "x": 148.4,
        "y": 57.6,
        "label": "NO"
      },
      "com": {
        "x": 148.4,
        "y": 57.6,
        "label": "COM"
      },
      "nc": {
        "x": 148.4,
        "y": 57.6,
        "label": "NC"
      }
    }
  },
  "switch.rotary_encoder": {
    "width": 120,
    "height": 105,
    "origWidth": 120,
    "origHeight": 105,
    "trim": {
      "x": 23,
      "y": 20,
      "w": 822,
      "h": 720,
      "imgW": 868,
      "imgH": 760
    },
    "ports": {
      "clk": {
        "x": 40.9,
        "y": 96.6,
        "label": "CLK"
      },
      "dt": {
        "x": 50.4,
        "y": 96.6,
        "label": "DT"
      },
      "sw": {
        "x": 59.9,
        "y": 96.6,
        "label": "SW"
      },
      "vcc": {
        "x": 69.4,
        "y": 96.6,
        "label": "VCC"
      },
      "gnd": {
        "x": 78.9,
        "y": 96.6,
        "label": "GND"
      }
    }
  },
  "switch.slide": {
    "width": 84,
    "height": 84,
    "origWidth": 98,
    "origHeight": 98,
    "trim": {
      "x": 103,
      "y": 101,
      "w": 818,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 22.2,
        "y": 80.6,
        "label": "A"
      },
      "common": {
        "x": 41.9,
        "y": 80.6,
        "label": "COMMON"
      },
      "b": {
        "x": 61.7,
        "y": 80.6,
        "label": "B"
      }
    }
  },
  "switch.spdt": {
    "width": 84,
    "height": 84,
    "origWidth": 98,
    "origHeight": 98,
    "trim": {
      "x": 103,
      "y": 101,
      "w": 818,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 22.2,
        "y": 80.6,
        "label": "A"
      },
      "common": {
        "x": 41.9,
        "y": 80.6,
        "label": "COMMON"
      },
      "b": {
        "x": 61.7,
        "y": 80.6,
        "label": "B"
      }
    }
  },
  "switch.spst": {
    "width": 84,
    "height": 84,
    "origWidth": 98,
    "origHeight": 98,
    "trim": {
      "x": 103,
      "y": 101,
      "w": 818,
      "h": 822,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 22.2,
        "y": 80.6,
        "label": "A"
      },
      "b": {
        "x": 41.9,
        "y": 80.6,
        "label": "B"
      }
    }
  },
  "timer.ne555": {
    "width": 55,
    "height": 55,
    "origWidth": 76,
    "origHeight": 76,
    "trim": {
      "x": 2,
      "y": 3,
      "w": 1020,
      "h": 1018,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 4.9,
        "y": 2.8,
        "label": "VCC",
        "pin": 8,
        "side": "top"
      },
      "discharge": {
        "x": 20,
        "y": 2.8,
        "label": "DISCHARGE",
        "pin": 7,
        "side": "top"
      },
      "threshold": {
        "x": 35,
        "y": 2.8,
        "label": "THRESHOLD",
        "pin": 6,
        "side": "top"
      },
      "control": {
        "x": 50,
        "y": 2.8,
        "label": "CONTROL",
        "pin": 5,
        "side": "top"
      },
      "ground": {
        "x": 4.9,
        "y": 52.3,
        "label": "GROUND",
        "pin": 1,
        "side": "bottom"
      },
      "trigger": {
        "x": 20,
        "y": 52.3,
        "label": "TRIGGER",
        "pin": 2,
        "side": "bottom"
      },
      "output": {
        "x": 35,
        "y": 52.3,
        "label": "OUTPUT",
        "pin": 3,
        "side": "bottom"
      },
      "reset": {
        "x": 50,
        "y": 52.3,
        "label": "RESET",
        "pin": 4,
        "side": "bottom"
      }
    }
  },
  "semiconductor.zener_diode": {
    "width": 144,
    "height": 24,
    "origWidth": 144,
    "origHeight": 24,
    "trim": {
      "x": 102,
      "y": 473,
      "w": 820,
      "h": 78,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "anode": {
        "x": 2.0,
        "y": 12.0,
        "label": "ANODE",
        "side": "left"
      },
      "cathode": {
        "x": 142.0,
        "y": 12.0,
        "label": "CATHODE",
        "side": "right"
      }
    }
  },
  "ic.lm7805": {
    "width": 39,
    "height": 112,
    "origWidth": 39,
    "origHeight": 112,
    "trim": {
      "x": 368,
      "y": 102,
      "w": 288,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vin": {
        "x": 9.8,
        "y": 109.5,
        "label": "VIN",
        "side": "bottom"
      },
      "gnd": {
        "x": 19.4,
        "y": 109.5,
        "label": "GND",
        "side": "bottom"
      },
      "vout": {
        "x": 29.1,
        "y": 109.5,
        "label": "VOUT",
        "side": "bottom"
      }
    }
  },
  "ic.lm317": {
    "width": 39,
    "height": 112,
    "origWidth": 39,
    "origHeight": 112,
    "trim": {
      "x": 368,
      "y": 102,
      "w": 288,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "adj": {
        "x": 9.8,
        "y": 109.5,
        "label": "ADJ",
        "side": "bottom"
      },
      "vout": {
        "x": 19.4,
        "y": 109.5,
        "label": "VOUT",
        "side": "bottom"
      },
      "vin": {
        "x": 29.1,
        "y": 109.5,
        "label": "VIN",
        "side": "bottom"
      }
    }
  },
  "ic.74hc595": {
    "width": 148,
    "height": 71,
    "origWidth": 148,
    "origHeight": 71,
    "trim": {
      "x": 102,
      "y": 315,
      "w": 820,
      "h": 394,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "qb": {
        "x": 5.4,
        "y": 68.5,
        "label": "QB",
        "side": "bottom"
      },
      "qc": {
        "x": 24.9,
        "y": 68.5,
        "label": "QC",
        "side": "bottom"
      },
      "qd": {
        "x": 44.5,
        "y": 68.5,
        "label": "QD",
        "side": "bottom"
      },
      "qe": {
        "x": 64.0,
        "y": 68.5,
        "label": "QE",
        "side": "bottom"
      },
      "qf": {
        "x": 83.5,
        "y": 68.5,
        "label": "QF",
        "side": "bottom"
      },
      "qg": {
        "x": 103.0,
        "y": 68.5,
        "label": "QG",
        "side": "bottom"
      },
      "qh": {
        "x": 122.6,
        "y": 68.5,
        "label": "QH",
        "side": "bottom"
      },
      "gnd": {
        "x": 142.1,
        "y": 68.5,
        "label": "GND",
        "side": "bottom"
      },
      "qh_prime": {
        "x": 142.1,
        "y": 2.5,
        "label": "QH'",
        "side": "top"
      },
      "srclr": {
        "x": 122.6,
        "y": 2.5,
        "label": "SRCLR",
        "side": "top"
      },
      "srclk": {
        "x": 103.0,
        "y": 2.5,
        "label": "SRCLK",
        "side": "top"
      },
      "rclk": {
        "x": 83.5,
        "y": 2.5,
        "label": "RCLK",
        "side": "top"
      },
      "oe": {
        "x": 64.0,
        "y": 2.5,
        "label": "OE",
        "side": "top"
      },
      "ser": {
        "x": 44.5,
        "y": 2.5,
        "label": "SER",
        "side": "top"
      },
      "qa": {
        "x": 24.9,
        "y": 2.5,
        "label": "QA",
        "side": "top"
      },
      "vcc": {
        "x": 5.4,
        "y": 2.5,
        "label": "VCC",
        "side": "top"
      }
    }
  },
  "semiconductor.schottky_diode": {
    "width": 144,
    "height": 24,
    "origWidth": 144,
    "origHeight": 24,
    "trim": {
      "x": 102,
      "y": 462,
      "w": 820,
      "h": 100,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "anode": {
        "x": 2.0,
        "y": 12.0,
        "label": "ANODE",
        "side": "left"
      },
      "cathode": {
        "x": 142.0,
        "y": 12.0,
        "label": "CATHODE",
        "side": "right"
      }
    }
  },
  "semiconductor.bridge_rectifier": {
    "width": 74,
    "height": 116,
    "origWidth": 74,
    "origHeight": 116,
    "trim": {
      "x": 249,
      "y": 102,
      "w": 526,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "plus": {
        "x": 11.7,
        "y": 113.0,
        "label": "+",
        "side": "bottom"
      },
      "ac1": {
        "x": 28.5,
        "y": 113.0,
        "label": "AC1",
        "side": "bottom"
      },
      "ac2": {
        "x": 45.4,
        "y": 113.0,
        "label": "AC2",
        "side": "bottom"
      },
      "minus": {
        "x": 62.1,
        "y": 113.0,
        "label": "-",
        "side": "bottom"
      }
    }
  },
  "passive.glass_fuse": {
    "width": 140,
    "height": 31,
    "origWidth": 140,
    "origHeight": 31,
    "trim": {
      "x": 102,
      "y": 422,
      "w": 820,
      "h": 180,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 2.0,
        "y": 15.5,
        "label": "1",
        "side": "left"
      },
      "b": {
        "x": 138.0,
        "y": 15.5,
        "label": "2",
        "side": "right"
      }
    }
  },
  "passive.varistor_mov": {
    "width": 47,
    "height": 104,
    "origWidth": 47,
    "origHeight": 104,
    "trim": {
      "x": 328,
      "y": 102,
      "w": 368,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 8.8,
        "y": 101.5,
        "label": "1",
        "side": "bottom"
      },
      "b": {
        "x": 38.1,
        "y": 101.5,
        "label": "2",
        "side": "bottom"
      }
    }
  },
  "passive.crystal_hc49": {
    "width": 73,
    "height": 104,
    "origWidth": 73,
    "origHeight": 104,
    "trim": {
      "x": 224,
      "y": 102,
      "w": 576,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "xin": {
        "x": 20.2,
        "y": 101.5,
        "label": "X1",
        "side": "bottom"
      },
      "xout": {
        "x": 52.7,
        "y": 101.5,
        "label": "X2",
        "side": "bottom"
      }
    }
  },
  "passive.tantalum_capacitor": {
    "width": 28,
    "height": 96,
    "origWidth": 28,
    "origHeight": 96,
    "trim": {
      "x": 394,
      "y": 102,
      "w": 236,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "positive": {
        "x": 8.0,
        "y": 93.5,
        "label": "+",
        "side": "bottom"
      },
      "negative": {
        "x": 19.9,
        "y": 93.5,
        "label": "-",
        "side": "bottom"
      }
    }
  },
  "passive.trimmer_pot": {
    "width": 40,
    "height": 96,
    "origWidth": 40,
    "origHeight": 96,
    "trim": {
      "x": 342,
      "y": 102,
      "w": 340,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "1": {
        "x": 9.2,
        "y": 93.5,
        "label": "1",
        "side": "bottom"
      },
      "2": {
        "x": 19.9,
        "y": 93.5,
        "label": "WIPER",
        "side": "bottom"
      },
      "3": {
        "x": 30.6,
        "y": 93.5,
        "label": "3",
        "side": "bottom"
      }
    }
  },
  "switch.toggle_spdt": {
    "width": 41,
    "height": 112,
    "origWidth": 41,
    "origHeight": 112,
    "trim": {
      "x": 362,
      "y": 102,
      "w": 300,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 4.6,
        "y": 109.5,
        "label": "A",
        "side": "bottom"
      },
      "common": {
        "x": 17.2,
        "y": 109.5,
        "label": "COM",
        "side": "bottom"
      },
      "b": {
        "x": 29.9,
        "y": 109.5,
        "label": "B",
        "side": "bottom"
      }
    }
  },
  "switch.reed_switch": {
    "width": 144,
    "height": 24,
    "origWidth": 144,
    "origHeight": 24,
    "trim": {
      "x": 102,
      "y": 479,
      "w": 820,
      "h": 66,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "a": {
        "x": 2.0,
        "y": 12.0,
        "label": "1",
        "side": "left"
      },
      "b": {
        "x": 142.0,
        "y": 12.0,
        "label": "2",
        "side": "right"
      }
    }
  },
  "ic.pc817": {
    "width": 65,
    "height": 92,
    "origWidth": 65,
    "origHeight": 92,
    "trim": {
      "x": 224,
      "y": 102,
      "w": 576,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "anode": {
        "x": 19.7,
        "y": 89.5,
        "label": "A",
        "side": "bottom"
      },
      "cathode": {
        "x": 45.1,
        "y": 89.5,
        "label": "K",
        "side": "bottom"
      },
      "emitter": {
        "x": 45.1,
        "y": 2.5,
        "label": "E",
        "side": "top"
      },
      "collector": {
        "x": 19.7,
        "y": 2.5,
        "label": "C",
        "side": "top"
      }
    }
  },
  "semiconductor.tip120": {
    "width": 40,
    "height": 114,
    "origWidth": 40,
    "origHeight": 114,
    "trim": {
      "x": 368,
      "y": 102,
      "w": 288,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "base": {
        "x": 10.0,
        "y": 111.5,
        "label": "B",
        "side": "bottom"
      },
      "collector": {
        "x": 19.9,
        "y": 111.5,
        "label": "C",
        "side": "bottom"
      },
      "emitter": {
        "x": 29.9,
        "y": 111.5,
        "label": "E",
        "side": "bottom"
      }
    }
  },
  "semiconductor.triac_bt136": {
    "width": 40,
    "height": 114,
    "origWidth": 40,
    "origHeight": 114,
    "trim": {
      "x": 368,
      "y": 102,
      "w": 288,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "mt1": {
        "x": 10.0,
        "y": 111.5,
        "label": "MT1",
        "side": "bottom"
      },
      "mt2": {
        "x": 19.9,
        "y": 111.5,
        "label": "MT2",
        "side": "bottom"
      },
      "gate": {
        "x": 29.9,
        "y": 111.5,
        "label": "GATE",
        "side": "bottom"
      }
    }
  },
  "display.tm1637": {
    "width": 176,
    "height": 109,
    "origWidth": 176,
    "origHeight": 109,
    "trim": {
      "x": 102,
      "y": 258,
      "w": 820,
      "h": 508,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "clk": {
        "x": 21.7,
        "y": 101.3,
        "label": "CLK",
        "side": "bottom"
      },
      "dio": {
        "x": 32.3,
        "y": 101.3,
        "label": "DIO",
        "side": "bottom"
      },
      "vcc": {
        "x": 43.0,
        "y": 101.4,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 53.6,
        "y": 101.4,
        "label": "GND",
        "side": "bottom"
      }
    }
  },
  "display.max7219_matrix": {
    "width": 113,
    "height": 156,
    "origWidth": 113,
    "origHeight": 156,
    "trim": {
      "x": 214,
      "y": 102,
      "w": 596,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 38.5,
        "y": 149.5,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 47.4,
        "y": 149.5,
        "label": "GND",
        "side": "bottom"
      },
      "din": {
        "x": 56.4,
        "y": 149.5,
        "label": "DIN",
        "side": "bottom"
      },
      "cs": {
        "x": 65.4,
        "y": 149.5,
        "label": "CS",
        "side": "bottom"
      },
      "clk": {
        "x": 74.3,
        "y": 149.5,
        "label": "CLK",
        "side": "bottom"
      }
    }
  },
  "ic.ds3231": {
    "width": 136,
    "height": 82,
    "origWidth": 136,
    "origHeight": 82,
    "trim": {
      "x": 102,
      "y": 264,
      "w": 820,
      "h": 496,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "32k": {
        "x": 8.6,
        "y": 75.8,
        "label": "32K",
        "side": "bottom"
      },
      "sqw": {
        "x": 17.6,
        "y": 75.8,
        "label": "SQW",
        "side": "bottom"
      },
      "scl": {
        "x": 26.7,
        "y": 75.8,
        "label": "SCL",
        "side": "bottom"
      },
      "sda": {
        "x": 35.8,
        "y": 75.8,
        "label": "SDA",
        "side": "bottom"
      },
      "vcc": {
        "x": 44.9,
        "y": 75.8,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 54.0,
        "y": 75.8,
        "label": "GND",
        "side": "bottom"
      }
    }
  },
  "interface.microsd_module": {
    "width": 142,
    "height": 78,
    "origWidth": 142,
    "origHeight": 78,
    "trim": {
      "x": 102,
      "y": 288,
      "w": 820,
      "h": 448,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "cs": {
        "x": 136.7,
        "y": 18.1,
        "label": "CS",
        "side": "right"
      },
      "sck": {
        "x": 136.7,
        "y": 26.3,
        "label": "SCK",
        "side": "right"
      },
      "mosi": {
        "x": 136.7,
        "y": 34.5,
        "label": "MOSI",
        "side": "right"
      },
      "miso": {
        "x": 136.7,
        "y": 42.8,
        "label": "MISO",
        "side": "right"
      },
      "vcc": {
        "x": 136.7,
        "y": 51.0,
        "label": "VCC",
        "side": "right"
      },
      "gnd": {
        "x": 136.7,
        "y": 59.3,
        "label": "GND",
        "side": "right"
      }
    }
  },
  "sensor.hx711": {
    "width": 140,
    "height": 30,
    "origWidth": 140,
    "origHeight": 30,
    "trim": {
      "x": 102,
      "y": 424,
      "w": 820,
      "h": 176,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
          "gnd": {
                "x": 137.65,
                "y": 9.64,
                "label": "GND",
                "side": "right"
          },
          "dt": {
                "x": 137.61,
                "y": 13.12,
                "label": "DT",
                "side": "right"
          },
          "sck": {
                "x": 137.65,
                "y": 16.62,
                "label": "SCK",
                "side": "right"
          },
          "vcc": {
                "x": 137.65,
                "y": 20.03,
                "label": "VCC",
                "side": "right"
          }
    }
  },
  "sensor.bmp280": {
    "width": 118,
    "height": 107,
    "origWidth": 118,
    "origHeight": 107,
    "trim": {
      "x": 102,
      "y": 140,
      "w": 820,
      "h": 744,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 12.1,
        "y": 95.1,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 30.8,
        "y": 95.1,
        "label": "GND",
        "side": "bottom"
      },
      "scl": {
        "x": 49.5,
        "y": 95.1,
        "label": "SCL",
        "side": "bottom"
      },
      "sda": {
        "x": 68.2,
        "y": 95.1,
        "label": "SDA",
        "side": "bottom"
      },
      "csb": {
        "x": 86.9,
        "y": 95.1,
        "label": "CSB",
        "side": "bottom"
      },
      "sdo": {
        "x": 105.6,
        "y": 95.1,
        "label": "SDO",
        "side": "bottom"
      }
    }
  },
  "sensor.joystick": {
    "width": 144,
    "height": 131,
    "origWidth": 144,
    "origHeight": 131,
    "trim": {
      "x": 102,
      "y": 138,
      "w": 820,
      "h": 748,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "gnd": {
        "x": 50.4,
        "y": 123.4,
        "label": "GND",
        "side": "bottom"
      },
      "vcc": {
        "x": 61.2,
        "y": 123.4,
        "label": "+5V",
        "side": "bottom"
      },
      "vrx": {
        "x": 71.9,
        "y": 123.4,
        "label": "VRx",
        "side": "bottom"
      },
      "vry": {
        "x": 82.6,
        "y": 123.4,
        "label": "VRy",
        "side": "bottom"
      },
      "sw": {
        "x": 93.4,
        "y": 123.4,
        "label": "SW",
        "side": "bottom"
      }
    }
  },
  "sensor.hall_a3144": {
    "width": 27,
    "height": 104,
    "origWidth": 27,
    "origHeight": 104,
    "trim": {
      "x": 404,
      "y": 102,
      "w": 216,
      "h": 820,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "vcc": {
        "x": 6.3,
        "y": 101.5,
        "label": "VCC",
        "side": "bottom"
      },
      "gnd": {
        "x": 13.4,
        "y": 101.5,
        "label": "GND",
        "side": "bottom"
      },
      "out": {
        "x": 20.6,
        "y": 101.5,
        "label": "OUT",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_leonardo": {
    "width": 360,
    "height": 256,
    "origWidth": 360,
    "origHeight": 256,
    "trim": {
      "x": 102,
      "y": 221,
      "w": 820,
      "h": 582,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "scl": {
        "x": 121.2,
        "y": 12.3,
        "label": "SCL",
        "side": "top"
      },
      "sda": {
        "x": 133.3,
        "y": 12.3,
        "label": "SDA",
        "side": "top"
      },
      "aref": {
        "x": 145.5,
        "y": 12.3,
        "label": "AREF",
        "side": "top"
      },
      "gnd2": {
        "x": 157.6,
        "y": 12.3,
        "label": "GND",
        "side": "top"
      },
      "d13": {
        "x": 169.7,
        "y": 12.3,
        "label": "D13",
        "side": "top"
      },
      "d12": {
        "x": 181.9,
        "y": 12.3,
        "label": "D12",
        "side": "top"
      },
      "d11": {
        "x": 194.0,
        "y": 12.3,
        "label": "D11",
        "side": "top"
      },
      "d10": {
        "x": 206.1,
        "y": 12.3,
        "label": "D10",
        "side": "top"
      },
      "d9": {
        "x": 218.3,
        "y": 12.3,
        "label": "D9",
        "side": "top"
      },
      "d8": {
        "x": 230.4,
        "y": 12.3,
        "label": "D8",
        "side": "top"
      },
      "d7": {
        "x": 249.9,
        "y": 12.3,
        "label": "D7",
        "side": "top"
      },
      "d6": {
        "x": 262.0,
        "y": 12.3,
        "label": "D6",
        "side": "top"
      },
      "d5": {
        "x": 274.2,
        "y": 12.3,
        "label": "D5",
        "side": "top"
      },
      "d4": {
        "x": 286.3,
        "y": 12.3,
        "label": "D4",
        "side": "top"
      },
      "d3": {
        "x": 298.4,
        "y": 12.3,
        "label": "D3",
        "side": "top"
      },
      "d2": {
        "x": 310.5,
        "y": 12.3,
        "label": "D2",
        "side": "top"
      },
      "d1": {
        "x": 322.7,
        "y": 12.3,
        "label": "TX1",
        "side": "top"
      },
      "d0": {
        "x": 334.8,
        "y": 12.3,
        "label": "RX0",
        "side": "top"
      },
      "ioref": {
        "x": 164.9,
        "y": 241.8,
        "label": "IOREF",
        "side": "bottom"
      },
      "reset": {
        "x": 177.1,
        "y": 241.8,
        "label": "RST",
        "side": "bottom"
      },
      "3v3": {
        "x": 189.2,
        "y": 241.8,
        "label": "3.3V",
        "side": "bottom"
      },
      "5v": {
        "x": 201.4,
        "y": 241.8,
        "label": "5V",
        "side": "bottom"
      },
      "gnd": {
        "x": 213.5,
        "y": 241.8,
        "label": "GND",
        "side": "bottom"
      },
      "gnd1": {
        "x": 225.7,
        "y": 241.8,
        "label": "GND",
        "side": "bottom"
      },
      "vin": {
        "x": 237.8,
        "y": 241.8,
        "label": "VIN",
        "side": "bottom"
      },
      "a0": {
        "x": 262.1,
        "y": 241.8,
        "label": "A0",
        "side": "bottom"
      },
      "a1": {
        "x": 274.2,
        "y": 241.8,
        "label": "A1",
        "side": "bottom"
      },
      "a2": {
        "x": 286.4,
        "y": 241.8,
        "label": "A2",
        "side": "bottom"
      },
      "a3": {
        "x": 298.5,
        "y": 241.8,
        "label": "A3",
        "side": "bottom"
      },
      "a4": {
        "x": 310.7,
        "y": 241.8,
        "label": "A4",
        "side": "bottom"
      },
      "a5": {
        "x": 322.8,
        "y": 241.8,
        "label": "A5",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_uno_r4_wifi": {
    "width": 360,
    "height": 256,
    "origWidth": 360,
    "origHeight": 256,
    "trim": {
      "x": 102,
      "y": 221,
      "w": 820,
      "h": 582,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "scl": {
        "x": 121.2,
        "y": 12.3,
        "label": "SCL",
        "side": "top"
      },
      "sda": {
        "x": 133.3,
        "y": 12.3,
        "label": "SDA",
        "side": "top"
      },
      "aref": {
        "x": 145.5,
        "y": 12.3,
        "label": "AREF",
        "side": "top"
      },
      "gnd2": {
        "x": 157.6,
        "y": 12.3,
        "label": "GND",
        "side": "top"
      },
      "d13": {
        "x": 169.7,
        "y": 12.3,
        "label": "D13",
        "side": "top"
      },
      "d12": {
        "x": 181.9,
        "y": 12.3,
        "label": "D12",
        "side": "top"
      },
      "d11": {
        "x": 194.0,
        "y": 12.3,
        "label": "D11",
        "side": "top"
      },
      "d10": {
        "x": 206.1,
        "y": 12.3,
        "label": "D10",
        "side": "top"
      },
      "d9": {
        "x": 218.3,
        "y": 12.3,
        "label": "D9",
        "side": "top"
      },
      "d8": {
        "x": 230.4,
        "y": 12.3,
        "label": "D8",
        "side": "top"
      },
      "d7": {
        "x": 249.9,
        "y": 12.3,
        "label": "D7",
        "side": "top"
      },
      "d6": {
        "x": 262.0,
        "y": 12.3,
        "label": "D6",
        "side": "top"
      },
      "d5": {
        "x": 274.2,
        "y": 12.3,
        "label": "D5",
        "side": "top"
      },
      "d4": {
        "x": 286.3,
        "y": 12.3,
        "label": "D4",
        "side": "top"
      },
      "d3": {
        "x": 298.4,
        "y": 12.3,
        "label": "D3",
        "side": "top"
      },
      "d2": {
        "x": 310.5,
        "y": 12.3,
        "label": "D2",
        "side": "top"
      },
      "d1": {
        "x": 322.7,
        "y": 12.3,
        "label": "TX1",
        "side": "top"
      },
      "d0": {
        "x": 334.8,
        "y": 12.3,
        "label": "RX0",
        "side": "top"
      },
      "ioref": {
        "x": 164.9,
        "y": 241.8,
        "label": "IOREF",
        "side": "bottom"
      },
      "reset": {
        "x": 177.1,
        "y": 241.8,
        "label": "RST",
        "side": "bottom"
      },
      "3v3": {
        "x": 189.2,
        "y": 241.8,
        "label": "3.3V",
        "side": "bottom"
      },
      "5v": {
        "x": 201.4,
        "y": 241.8,
        "label": "5V",
        "side": "bottom"
      },
      "gnd": {
        "x": 213.5,
        "y": 241.8,
        "label": "GND",
        "side": "bottom"
      },
      "gnd1": {
        "x": 225.7,
        "y": 241.8,
        "label": "GND",
        "side": "bottom"
      },
      "vin": {
        "x": 237.8,
        "y": 241.8,
        "label": "VIN",
        "side": "bottom"
      },
      "a0": {
        "x": 262.1,
        "y": 241.8,
        "label": "A0",
        "side": "bottom"
      },
      "a1": {
        "x": 274.2,
        "y": 241.8,
        "label": "A1",
        "side": "bottom"
      },
      "a2": {
        "x": 286.4,
        "y": 241.8,
        "label": "A2",
        "side": "bottom"
      },
      "a3": {
        "x": 298.5,
        "y": 241.8,
        "label": "A3",
        "side": "bottom"
      },
      "a4": {
        "x": 310.7,
        "y": 241.8,
        "label": "A4",
        "side": "bottom"
      },
      "a5": {
        "x": 322.8,
        "y": 241.8,
        "label": "A5",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_due": {
    "width": 440,
    "height": 217,
    "origWidth": 440,
    "origHeight": 217,
    "trim": {
      "x": 102,
      "y": 310,
      "w": 820,
      "h": 404,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
          "scl": {
                "x": 103.3,
                "y": 10.7,
                "label": "SCL1",
                "side": "top"
          },
          "sda": {
                "x": 113.6,
                "y": 10.7,
                "label": "SDA1",
                "side": "top"
          },
          "aref": {
                "x": 123.8,
                "y": 10.7,
                "label": "AREF",
                "side": "top"
          },
          "gnd2": {
                "x": 134.1,
                "y": 10.7,
                "label": "GND",
                "side": "top"
          },
          "d13": {
                "x": 144.3,
                "y": 10.7,
                "label": "D13",
                "side": "top"
          },
          "d12": {
                "x": 154.6,
                "y": 10.7,
                "label": "D12",
                "side": "top"
          },
          "d11": {
                "x": 164.8,
                "y": 10.7,
                "label": "D11",
                "side": "top"
          },
          "d10": {
                "x": 175.1,
                "y": 10.7,
                "label": "D10",
                "side": "top"
          },
          "d9": {
                "x": 185.3,
                "y": 10.7,
                "label": "D9",
                "side": "top"
          },
          "d8": {
                "x": 195.6,
                "y": 10.7,
                "label": "D8",
                "side": "top"
          },
          "d7": {
                "x": 212.8,
                "y": 10.7,
                "label": "D7",
                "side": "top"
          },
          "d6": {
                "x": 223.0,
                "y": 10.7,
                "label": "D6",
                "side": "top"
          },
          "d5": {
                "x": 233.2,
                "y": 10.7,
                "label": "D5",
                "side": "top"
          },
          "d4": {
                "x": 243.4,
                "y": 10.7,
                "label": "D4",
                "side": "top"
          },
          "d3": {
                "x": 253.5,
                "y": 10.7,
                "label": "D3",
                "side": "top"
          },
          "d2": {
                "x": 263.7,
                "y": 10.7,
                "label": "D2",
                "side": "top"
          },
          "d1": {
                "x": 273.9,
                "y": 10.7,
                "label": "TX0",
                "side": "top"
          },
          "d0": {
                "x": 284.1,
                "y": 10.7,
                "label": "RX0",
                "side": "top"
          },
          "d14": {
                "x": 299.7,
                "y": 10.7,
                "label": "TX3",
                "side": "top"
          },
          "d15": {
                "x": 309.9,
                "y": 10.7,
                "label": "RX3",
                "side": "top"
          },
          "d16": {
                "x": 320.1,
                "y": 10.7,
                "label": "TX2",
                "side": "top"
          },
          "d17": {
                "x": 330.3,
                "y": 10.7,
                "label": "RX2",
                "side": "top"
          },
          "d18": {
                "x": 340.5,
                "y": 10.7,
                "label": "TX1",
                "side": "top"
          },
          "d19": {
                "x": 350.7,
                "y": 10.7,
                "label": "RX1",
                "side": "top"
          },
          "d20": {
                "x": 360.9,
                "y": 10.7,
                "label": "SDA",
                "side": "top"
          },
          "d21": {
                "x": 371.1,
                "y": 10.7,
                "label": "SCL",
                "side": "top"
          },
          "ioref": {
                "x": 140.3,
                "y": 206.0,
                "label": "IOREF",
                "side": "bottom"
          },
          "reset": {
                "x": 150.5,
                "y": 206.0,
                "label": "RST",
                "side": "bottom"
          },
          "3v3": {
                "x": 160.7,
                "y": 206.0,
                "label": "3.3V",
                "side": "bottom"
          },
          "5v": {
                "x": 170.9,
                "y": 206.0,
                "label": "5V",
                "side": "bottom"
          },
          "gnd": {
                "x": 181.1,
                "y": 206.0,
                "label": "GND",
                "side": "bottom"
          },
          "gnd1": {
                "x": 191.3,
                "y": 206.0,
                "label": "GND",
                "side": "bottom"
          },
          "vin": {
                "x": 201.5,
                "y": 206.0,
                "label": "VIN",
                "side": "bottom"
          },
          "a0": {
                "x": 223.0,
                "y": 206.0,
                "label": "A0",
                "side": "bottom"
          },
          "a1": {
                "x": 233.2,
                "y": 206.0,
                "label": "A1",
                "side": "bottom"
          },
          "a2": {
                "x": 243.4,
                "y": 206.0,
                "label": "A2",
                "side": "bottom"
          },
          "a3": {
                "x": 253.6,
                "y": 206.0,
                "label": "A3",
                "side": "bottom"
          },
          "a4": {
                "x": 263.7,
                "y": 206.0,
                "label": "A4",
                "side": "bottom"
          },
          "a5": {
                "x": 273.9,
                "y": 206.0,
                "label": "A5",
                "side": "bottom"
          },
          "a6": {
                "x": 284.1,
                "y": 206.0,
                "label": "A6",
                "side": "bottom"
          },
          "a7": {
                "x": 294.3,
                "y": 206.0,
                "label": "A7",
                "side": "bottom"
          },
          "a8": {
                "x": 316.3,
                "y": 206.0,
                "label": "A8",
                "side": "bottom"
          },
          "a9": {
                "x": 326.5,
                "y": 206.0,
                "label": "A9",
                "side": "bottom"
          },
          "a10": {
                "x": 336.7,
                "y": 206.0,
                "label": "A10",
                "side": "bottom"
          },
          "a11": {
                "x": 346.9,
                "y": 206.0,
                "label": "A11",
                "side": "bottom"
          },
          "dac0": {
                "x": 357.1,
                "y": 206.0,
                "label": "DAC0",
                "side": "bottom"
          },
          "dac1": {
                "x": 367.3,
                "y": 206.0,
                "label": "DAC1",
                "side": "bottom"
          },
          "canrx": {
                "x": 377.5,
                "y": 206.0,
                "label": "CANRX",
                "side": "bottom"
          },
          "cantx": {
                "x": 387.7,
                "y": 206.0,
                "label": "CANTX",
                "side": "bottom"
          },
          "gnd3": {
                "x": 413.7,
                "y": 21.5,
                "label": "GND",
                "side": "right"
          },
          "gnd4": {
                "x": 424.2,
                "y": 21.5,
                "label": "GND",
                "side": "right"
          },
          "d52": {
                "x": 413.7,
                "y": 31.7,
                "label": "D52",
                "side": "right"
          },
          "d53": {
                "x": 424.2,
                "y": 31.7,
                "label": "D53",
                "side": "right"
          },
          "d50": {
                "x": 413.7,
                "y": 41.9,
                "label": "D50",
                "side": "right"
          },
          "d51": {
                "x": 424.2,
                "y": 41.9,
                "label": "D51",
                "side": "right"
          },
          "d48": {
                "x": 413.7,
                "y": 52.1,
                "label": "D48",
                "side": "right"
          },
          "d49": {
                "x": 424.2,
                "y": 52.1,
                "label": "D49",
                "side": "right"
          },
          "d46": {
                "x": 413.7,
                "y": 62.3,
                "label": "D46",
                "side": "right"
          },
          "d47": {
                "x": 424.2,
                "y": 62.3,
                "label": "D47",
                "side": "right"
          },
          "d44": {
                "x": 413.7,
                "y": 72.5,
                "label": "D44",
                "side": "right"
          },
          "d45": {
                "x": 424.2,
                "y": 72.5,
                "label": "D45",
                "side": "right"
          },
          "d42": {
                "x": 413.7,
                "y": 82.7,
                "label": "D42",
                "side": "right"
          },
          "d43": {
                "x": 424.2,
                "y": 82.7,
                "label": "D43",
                "side": "right"
          },
          "d40": {
                "x": 413.7,
                "y": 92.9,
                "label": "D40",
                "side": "right"
          },
          "d41": {
                "x": 424.2,
                "y": 92.9,
                "label": "D41",
                "side": "right"
          },
          "d38": {
                "x": 413.7,
                "y": 103.1,
                "label": "D38",
                "side": "right"
          },
          "d39": {
                "x": 424.2,
                "y": 103.1,
                "label": "D39",
                "side": "right"
          },
          "d36": {
                "x": 413.7,
                "y": 113.4,
                "label": "D36",
                "side": "right"
          },
          "d37": {
                "x": 424.2,
                "y": 113.4,
                "label": "D37",
                "side": "right"
          },
          "d34": {
                "x": 413.7,
                "y": 123.6,
                "label": "D34",
                "side": "right"
          },
          "d35": {
                "x": 424.2,
                "y": 123.6,
                "label": "D35",
                "side": "right"
          },
          "d32": {
                "x": 413.7,
                "y": 133.8,
                "label": "D32",
                "side": "right"
          },
          "d33": {
                "x": 424.2,
                "y": 133.8,
                "label": "D33",
                "side": "right"
          },
          "d30": {
                "x": 413.7,
                "y": 144.0,
                "label": "D30",
                "side": "right"
          },
          "d31": {
                "x": 424.2,
                "y": 144.0,
                "label": "D31",
                "side": "right"
          },
          "d28": {
                "x": 413.7,
                "y": 154.2,
                "label": "D28",
                "side": "right"
          },
          "d29": {
                "x": 424.2,
                "y": 154.2,
                "label": "D29",
                "side": "right"
          },
          "d26": {
                "x": 413.7,
                "y": 164.4,
                "label": "D26",
                "side": "right"
          },
          "d27": {
                "x": 424.2,
                "y": 164.4,
                "label": "D27",
                "side": "right"
          },
          "d24": {
                "x": 413.7,
                "y": 174.6,
                "label": "D24",
                "side": "right"
          },
          "d25": {
                "x": 424.2,
                "y": 174.6,
                "label": "D25",
                "side": "right"
          },
          "d22": {
                "x": 413.7,
                "y": 184.8,
                "label": "D22",
                "side": "right"
          },
          "d23": {
                "x": 424.2,
                "y": 184.8,
                "label": "D23",
                "side": "right"
          },
          "5v2": {
                "x": 413.7,
                "y": 195.0,
                "label": "5V",
                "side": "right"
          },
          "5v3": {
                "x": 424.2,
                "y": 195.0,
                "label": "5V",
                "side": "right"
          }
    }
  },
  "mcu.arduino_nano_every": {
    "width": 258,
    "height": 101,
    "origWidth": 258,
    "origHeight": 101,
    "trim": {
      "x": 102,
      "y": 352,
      "w": 820,
      "h": 320,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "d12": {
        "x": 33.0,
        "y": 7.2,
        "label": "D12",
        "side": "top"
      },
      "d11": {
        "x": 47.2,
        "y": 7.2,
        "label": "D11",
        "side": "top"
      },
      "d10": {
        "x": 61.3,
        "y": 7.2,
        "label": "D10",
        "side": "top"
      },
      "d9": {
        "x": 75.5,
        "y": 7.2,
        "label": "D9",
        "side": "top"
      },
      "d8": {
        "x": 89.7,
        "y": 7.2,
        "label": "D8",
        "side": "top"
      },
      "d7": {
        "x": 103.8,
        "y": 7.2,
        "label": "D7",
        "side": "top"
      },
      "d6": {
        "x": 118.0,
        "y": 7.2,
        "label": "D6",
        "side": "top"
      },
      "d5": {
        "x": 132.2,
        "y": 7.2,
        "label": "D5",
        "side": "top"
      },
      "d4": {
        "x": 146.3,
        "y": 7.2,
        "label": "D4",
        "side": "top"
      },
      "d3": {
        "x": 160.5,
        "y": 7.2,
        "label": "D3",
        "side": "top"
      },
      "d2": {
        "x": 174.6,
        "y": 7.2,
        "label": "D2",
        "side": "top"
      },
      "gnd2": {
        "x": 188.8,
        "y": 7.2,
        "label": "GND",
        "side": "top"
      },
      "rst2": {
        "x": 203.0,
        "y": 7.2,
        "label": "RST",
        "side": "top"
      },
      "d0": {
        "x": 217.1,
        "y": 7.2,
        "label": "RX0",
        "side": "top"
      },
      "d1": {
        "x": 231.3,
        "y": 7.2,
        "label": "TX1",
        "side": "top"
      },
      "d13": {
        "x": 33.0,
        "y": 92.4,
        "label": "D13",
        "side": "bottom"
      },
      "3v3": {
        "x": 47.2,
        "y": 92.4,
        "label": "3V3",
        "side": "bottom"
      },
      "aref": {
        "x": 61.3,
        "y": 92.4,
        "label": "AREF",
        "side": "bottom"
      },
      "a0": {
        "x": 75.5,
        "y": 92.4,
        "label": "A0",
        "side": "bottom"
      },
      "a1": {
        "x": 89.7,
        "y": 92.4,
        "label": "A1",
        "side": "bottom"
      },
      "a2": {
        "x": 103.8,
        "y": 92.4,
        "label": "A2",
        "side": "bottom"
      },
      "a3": {
        "x": 118.0,
        "y": 92.4,
        "label": "A3",
        "side": "bottom"
      },
      "a4": {
        "x": 132.2,
        "y": 92.4,
        "label": "A4",
        "side": "bottom"
      },
      "a5": {
        "x": 146.3,
        "y": 92.4,
        "label": "A5",
        "side": "bottom"
      },
      "a6": {
        "x": 160.5,
        "y": 92.4,
        "label": "A6",
        "side": "bottom"
      },
      "a7": {
        "x": 174.6,
        "y": 92.4,
        "label": "A7",
        "side": "bottom"
      },
      "5v": {
        "x": 188.8,
        "y": 92.4,
        "label": "5V",
        "side": "bottom"
      },
      "reset": {
        "x": 203.0,
        "y": 92.4,
        "label": "RST",
        "side": "bottom"
      },
      "gnd": {
        "x": 217.1,
        "y": 92.4,
        "label": "GND",
        "side": "bottom"
      },
      "vin": {
        "x": 231.3,
        "y": 92.4,
        "label": "VIN",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_nano_33_iot": {
    "width": 258,
    "height": 101,
    "origWidth": 258,
    "origHeight": 101,
    "trim": {
      "x": 102,
      "y": 352,
      "w": 820,
      "h": 320,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
      "d12": {
        "x": 33.0,
        "y": 7.2,
        "label": "D12",
        "side": "top"
      },
      "d11": {
        "x": 47.2,
        "y": 7.2,
        "label": "D11",
        "side": "top"
      },
      "d10": {
        "x": 61.3,
        "y": 7.2,
        "label": "D10",
        "side": "top"
      },
      "d9": {
        "x": 75.5,
        "y": 7.2,
        "label": "D9",
        "side": "top"
      },
      "d8": {
        "x": 89.7,
        "y": 7.2,
        "label": "D8",
        "side": "top"
      },
      "d7": {
        "x": 103.8,
        "y": 7.2,
        "label": "D7",
        "side": "top"
      },
      "d6": {
        "x": 118.0,
        "y": 7.2,
        "label": "D6",
        "side": "top"
      },
      "d5": {
        "x": 132.2,
        "y": 7.2,
        "label": "D5",
        "side": "top"
      },
      "d4": {
        "x": 146.3,
        "y": 7.2,
        "label": "D4",
        "side": "top"
      },
      "d3": {
        "x": 160.5,
        "y": 7.2,
        "label": "D3",
        "side": "top"
      },
      "d2": {
        "x": 174.6,
        "y": 7.2,
        "label": "D2",
        "side": "top"
      },
      "gnd2": {
        "x": 188.8,
        "y": 7.2,
        "label": "GND",
        "side": "top"
      },
      "rst2": {
        "x": 203.0,
        "y": 7.2,
        "label": "RST",
        "side": "top"
      },
      "d0": {
        "x": 217.1,
        "y": 7.2,
        "label": "RX0",
        "side": "top"
      },
      "d1": {
        "x": 231.3,
        "y": 7.2,
        "label": "TX1",
        "side": "top"
      },
      "d13": {
        "x": 33.0,
        "y": 92.4,
        "label": "D13",
        "side": "bottom"
      },
      "3v3": {
        "x": 47.2,
        "y": 92.4,
        "label": "3V3",
        "side": "bottom"
      },
      "aref": {
        "x": 61.3,
        "y": 92.4,
        "label": "AREF",
        "side": "bottom"
      },
      "a0": {
        "x": 75.5,
        "y": 92.4,
        "label": "A0",
        "side": "bottom"
      },
      "a1": {
        "x": 89.7,
        "y": 92.4,
        "label": "A1",
        "side": "bottom"
      },
      "a2": {
        "x": 103.8,
        "y": 92.4,
        "label": "A2",
        "side": "bottom"
      },
      "a3": {
        "x": 118.0,
        "y": 92.4,
        "label": "A3",
        "side": "bottom"
      },
      "a4": {
        "x": 132.2,
        "y": 92.4,
        "label": "A4",
        "side": "bottom"
      },
      "a5": {
        "x": 146.3,
        "y": 92.4,
        "label": "A5",
        "side": "bottom"
      },
      "a6": {
        "x": 160.5,
        "y": 92.4,
        "label": "A6",
        "side": "bottom"
      },
      "a7": {
        "x": 174.6,
        "y": 92.4,
        "label": "A7",
        "side": "bottom"
      },
      "5v": {
        "x": 188.8,
        "y": 92.4,
        "label": "VUSB",
        "side": "bottom"
      },
      "reset": {
        "x": 203.0,
        "y": 92.4,
        "label": "RST",
        "side": "bottom"
      },
      "gnd": {
        "x": 217.1,
        "y": 92.4,
        "label": "GND",
        "side": "bottom"
      },
      "vin": {
        "x": 231.3,
        "y": 92.4,
        "label": "VIN",
        "side": "bottom"
      }
    }
  },
  "mcu.arduino_pro_mini": {
    "width": 216,
    "height": 114,
    "origWidth": 216,
    "origHeight": 114,
    "trim": {
      "x": 102,
      "y": 295,
      "w": 820,
      "h": 434,
      "imgW": 1024,
      "imgH": 1024
    },
    "ports": {
          "vin": {
                "x": 26.5,
                "y": 8.3,
                "label": "RAW",
                "side": "top"
          },
          "gnd": {
                "x": 42.8,
                "y": 8.3,
                "label": "GND",
                "side": "top"
          },
          "reset": {
                "x": 58.9,
                "y": 8.3,
                "label": "RST",
                "side": "top"
          },
          "5v": {
                "x": 74.9,
                "y": 8.3,
                "label": "VCC",
                "side": "top"
          },
          "a3": {
                "x": 91.0,
                "y": 8.3,
                "label": "A3",
                "side": "top"
          },
          "a2": {
                "x": 107.1,
                "y": 8.3,
                "label": "A2",
                "side": "top"
          },
          "a1": {
                "x": 123.4,
                "y": 8.3,
                "label": "A1",
                "side": "top"
          },
          "a0": {
                "x": 139.5,
                "y": 8.3,
                "label": "A0",
                "side": "top"
          },
          "d13": {
                "x": 155.5,
                "y": 8.3,
                "label": "D13",
                "side": "top"
          },
          "d12": {
                "x": 171.6,
                "y": 8.3,
                "label": "D12",
                "side": "top"
          },
          "d11": {
                "x": 187.7,
                "y": 8.3,
                "label": "D11",
                "side": "top"
          },
          "d10": {
                "x": 204.0,
                "y": 8.3,
                "label": "D10",
                "side": "top"
          },
          "d1": {
                "x": 26.5,
                "y": 104.7,
                "label": "TXO",
                "side": "bottom"
          },
          "d0": {
                "x": 42.8,
                "y": 104.7,
                "label": "RXI",
                "side": "bottom"
          },
          "rst2": {
                "x": 58.9,
                "y": 104.7,
                "label": "RST",
                "side": "bottom"
          },
          "gnd2": {
                "x": 74.9,
                "y": 104.7,
                "label": "GND",
                "side": "bottom"
          },
          "d2": {
                "x": 91.0,
                "y": 104.7,
                "label": "D2",
                "side": "bottom"
          },
          "d3": {
                "x": 107.1,
                "y": 104.7,
                "label": "D3",
                "side": "bottom"
          },
          "d4": {
                "x": 123.4,
                "y": 104.7,
                "label": "D4",
                "side": "bottom"
          },
          "d5": {
                "x": 139.5,
                "y": 104.7,
                "label": "D5",
                "side": "bottom"
          },
          "d6": {
                "x": 155.5,
                "y": 104.7,
                "label": "D6",
                "side": "bottom"
          },
          "d7": {
                "x": 171.6,
                "y": 104.7,
                "label": "D7",
                "side": "bottom"
          },
          "d8": {
                "x": 187.7,
                "y": 104.7,
                "label": "D8",
                "side": "bottom"
          },
          "d9": {
                "x": 204.0,
                "y": 104.7,
                "label": "D9",
                "side": "bottom"
          },
          "ftdi_blk": {
                "x": 9.1,
                "y": 16.2,
                "label": "BLK (GND)",
                "side": "left"
          },
          "ftdi_gnd": {
                "x": 9.1,
                "y": 32.2,
                "label": "GND",
                "side": "left"
          },
          "ftdi_vcc": {
                "x": 9.1,
                "y": 48.4,
                "label": "VCC",
                "side": "left"
          },
          "ftdi_rxi": {
                "x": 9.1,
                "y": 64.4,
                "label": "RXI (D0)",
                "side": "left"
          },
          "ftdi_txo": {
                "x": 9.1,
                "y": 80.5,
                "label": "TXO (D1)",
                "side": "left"
          },
          "ftdi_dtr": {
                "x": 9.1,
                "y": 96.6,
                "label": "GRN (DTR)",
                "side": "left"
          }
    }
  },
};

const TRIM_CACHE = new Map();
const SPEC_CACHE = new Map();
const INFLIGHT = new Set();
const LISTENERS = new Set();

for (const [id, entry] of Object.entries(PRECALIBRATED)) {
  const base = getComponentSpec(id);
  if (!base) continue;
  if (base.imageUrl && entry.trim) {
    TRIM_CACHE.set(base.imageUrl, entry.trim);
  }
  SPEC_CACHE.set(id, {
    ...base,
    width: entry.width,
    height: entry.height,
    hitbox: { x: 0, y: 0, width: entry.width, height: entry.height },
    ports: entry.ports,
  });
}

function notifyListeners() {
  for (const fn of LISTENERS) {
    try {
      fn();
    } catch {}
  }
}

export function subscribePortCalibration(fn) {
  LISTENERS.add(fn);
  return () => LISTENERS.delete(fn);
}

export function usePortCalibrationVersion() {
  const [ver, setVer] = useState(0);
  useEffect(() => subscribePortCalibration(() => setVer((v) => v + 1)), []);
  return ver;
}

export function getCachedImageTrim(imageUrl) {
  return imageUrl ? TRIM_CACHE.get(imageUrl) || null : null;
}

function isOpaquePixel(data, idx, hasAlpha, bgR, bgG, bgB) {
  if (hasAlpha) return data[idx + 3] > 28;
  return (
    Math.abs(data[idx] - bgR) +
      Math.abs(data[idx + 1] - bgG) +
      Math.abs(data[idx + 2] - bgB) >
    26
  );
}

function computeProportionalDimensions(base, trim) {
  const natRatio = trim.w / Math.max(1, trim.h);
  const ports = Object.values(base.ports || {});
  const topCount = ports.filter((p) => p.y < base.height * 0.35).length;
  const botCount = ports.filter((p) => p.y > base.height * 0.65).length;
  const maxRowPins = Math.max(topCount, botCount);

  if (maxRowPins >= 6 && natRatio >= 1.35) {
    const w = base.width;
    const h = Math.max(24, Math.round(w / natRatio));
    return { width: w, height: h };
  }

  const area = Math.max(1600, base.width * base.height);
  const width = Math.max(22, Math.round(Math.sqrt(area * natRatio)));
  const height = Math.max(22, Math.round(Math.sqrt(area / natRatio)));
  return { width, height };
}

export function ensureSpecCalibrated(modelId) {
  const base = getComponentSpec(modelId);
  if (!base || SKIP_IDS.has(base.id) || !base.imageUrl) return;
  if (SPEC_CACHE.has(base.id) || INFLIGHT.has(base.id)) return;

  INFLIGHT.add(base.id);
  const img = new Image();
  img.crossOrigin = "anonymous";
  img.onload = () => {
    const w = img.naturalWidth || img.width;
    const h = img.naturalHeight || img.height;
    if (!w || !h) {
      INFLIGHT.delete(base.id);
      return;
    }
    try {
      const canvas = document.createElement("canvas");
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(img, 0, 0);
      const { data } = ctx.getImageData(0, 0, w, h);

      let minX = w;
      let minY = h;
      let maxX = -1;
      let maxY = -1;
      const bgR = data[0];
      const bgG = data[1];
      const bgB = data[2];
      const hasAlpha = data[3] < 250;

      for (let y = 0; y < h; y++) {
        const row = y * w * 4;
        for (let x = 0; x < w; x++) {
          const i = row + x * 4;
          if (isOpaquePixel(data, i, hasAlpha, bgR, bgG, bgB)) {
            if (x < minX) minX = x;
            if (x > maxX) maxX = x;
            if (y < minY) minY = y;
            if (y > maxY) maxY = y;
          }
        }
      }

      const trim =
        maxX >= minX && maxY >= minY
          ? {
              x: Math.max(0, minX - 1),
              y: Math.max(0, minY - 1),
              w: Math.min(w, maxX - minX + 3),
              h: Math.min(h, maxY - minY + 3),
              imgW: w,
              imgH: h,
            }
          : { x: 0, y: 0, w, h, imgW: w, imgH: h };

      TRIM_CACHE.set(base.imageUrl, trim);
      const dims = computeProportionalDimensions(base, trim);

      SPEC_CACHE.set(base.id, {
        ...base,
        width: dims.width,
        height: dims.height,
        hitbox: { x: 0, y: 0, width: dims.width, height: dims.height },
        ports: base.ports,
      });
      notifyListeners();
    } catch {
    } finally {
      INFLIGHT.delete(base.id);
    }
  };
  img.onerror = () => {
    INFLIGHT.delete(base.id);
  };
  img.src = base.imageUrl;
}

function _baseGetCalibratedSpec(modelId) {
  const base = getComponentSpec(modelId);
  if (!base) return null;
  if (SKIP_IDS.has(base.id)) return base;
  ensureSpecCalibrated(base.id);
  return SPEC_CACHE.get(base.id) || base;
}

const _MANUAL_STORAGE_KEY = "mgix_pin_overrides";
let _MANUAL_OVERRIDES = {};
try {
  const _raw = localStorage.getItem(_MANUAL_STORAGE_KEY);
  if (_raw) {
    _MANUAL_OVERRIDES = JSON.parse(_raw) || {};
    const _fixed = ["source.voltage_ideal", "source.dc_supply", "source.current_ideal", "mcu.arduino_pro_mini", "mcu.arduino_due", "actuator.servo_motor", "sensor.hx711"];
    let _dirty = false;
    for (const _k of _fixed) { if (_MANUAL_OVERRIDES[_k]) { delete _MANUAL_OVERRIDES[_k]; _dirty = true; } }
    if (_dirty) try { localStorage.setItem(_MANUAL_STORAGE_KEY, JSON.stringify(_MANUAL_OVERRIDES)); } catch {}
  }
} catch {}

function _saveManualOverrides() {
  try {
    localStorage.setItem(_MANUAL_STORAGE_KEY, JSON.stringify(_MANUAL_OVERRIDES));
  } catch {}
}

export function setManualPortPosition(modelId, portName, x, y) {
  const base = getComponentSpec(modelId);
  const id = base?.id || modelId;
  if (!id) return;
  if (!_MANUAL_OVERRIDES[id]) _MANUAL_OVERRIDES[id] = {};
  _MANUAL_OVERRIDES[id][portName] = {
    x: Math.round(x * 10) / 10,
    y: Math.round(y * 10) / 10,
  };
  _saveManualOverrides();
  notifyListeners();
}

export function resetAllManualPortOverrides() {
  _MANUAL_OVERRIDES = {};
  _saveManualOverrides();
  notifyListeners();
}

export function hasManualPortOverrides() {
  return Object.keys(_MANUAL_OVERRIDES).length > 0;
}

export function getCalibratedSpec(modelId) {
  const resolved = _baseGetCalibratedSpec(modelId);
  if (!resolved || !resolved.ports) return resolved;
  const aliasSource = OVERRIDE_ALIAS_SOURCE[resolved.id];
  const overrides =
    _MANUAL_OVERRIDES[resolved.id] ||
    (aliasSource ? _MANUAL_OVERRIDES[aliasSource] : null);
  if (!overrides) return resolved;

  // Preserve original runtime dimensions for the user's 16 manually calibrated parts
  const pre = PRECALIBRATED[resolved.id];
  const keepW = pre?.origWidth || resolved.width;
  const keepH = pre?.origHeight || resolved.height;

  const mergedPorts = { ...resolved.ports };
  for (const [portName, pos] of Object.entries(overrides)) {
    if (mergedPorts[portName]) {
      mergedPorts[portName] = { ...mergedPorts[portName], x: pos.x, y: pos.y };
    }
  }
  return {
    ...resolved,
    width: keepW,
    height: keepH,
    hitbox: { x: 0, y: 0, width: keepW, height: keepH },
    ports: mergedPorts,
  };
}
