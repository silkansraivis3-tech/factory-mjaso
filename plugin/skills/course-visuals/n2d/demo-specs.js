/* The demo figures: every form and scene on real content (example words; a course's sources decide the real ones). */
window.N2D_DEMOS = [
 {
  "topic": "Marine engineering",
  "title": "Starting a centrifugal pump",
  "lines": [
   "Suction open, discharge valve shut, pump stopped.",
   "Start the pump against the shut valve: pressure builds, nothing flows.",
   "Open the discharge valve slowly: oil flows and the pressure settles."
  ],
  "spec": {
   "form": "scene",
   "scene": "pump_line",
   "say": "A centrifugal pump is started against a shut discharge valve, then the valve is opened slowly.",
   "from": {
    "name": "Settling tank",
    "level": 0.78
   },
   "to": {
    "name": "Service tank",
    "level": 0.22
   },
   "parts": [
    "filter",
    "pump",
    "gauge",
    "valve"
   ],
   "names": {
    "valve": "Discharge valve"
   },
   "steps": [
    {
     "line": 1
    },
    {
     "line": 2,
     "pump": "on",
     "tag": {
      "gauge": "Pressure up, no flow"
     }
    },
    {
     "line": 3,
     "valve": "open",
     "tag": {
      "valve": "Open slowly"
     }
    }
   ]
  }
 },
 {
  "topic": "Gas as fuel",
  "title": "The fuel's path, and the shutdown",
  "lines": [
   "LNG leaves the tank as a liquid, through the tank valve in the tank connection space.",
   "The vaporiser turns it into gas; the gas valve unit feeds it to the engine.",
   "A leak in the tank connection space: the gas detector alarms.",
   "Shutdown: the block valves shut, the gas between them bleeds to the vent mast, the engine stops."
  ],
  "spec": {
   "form": "scene",
   "scene": "fuel_gas",
   "say": "LNG flows from the tank through the vaporiser and the gas valve unit to the engine; a leak shuts it all down.",
   "parts": ["bunker", "vent", "detector"],
   "level": 0.62,
   "steps": [
    {"line": 1, "flow": "engine", "tag": {"tank": "Liquid out"}},
    {"line": 2, "tag": {"gvu": "Gas to engine"}},
    {"line": 3, "leak": "tcs", "tag": {"detector": "Gas detected"}},
    {"line": 4, "esd": true, "tag": {"gvu": "Blocks shut, bleed open"}}
   ]
  }
 },
 {
  "topic": "Navigation",
  "title": "Crossing: who gives way?",
  "lines": [
   "The bearing of the other ship does not change: risk of collision.",
   "She is on your starboard side: you see her red light, you give way.",
   "Alter to starboard early and pass astern of her."
  ],
  "spec": {
   "form": "scene",
   "scene": "crossing",
   "say": "A steady bearing means risk of collision; the ship that has the other on her starboard side gives way and passes astern.",
   "own": {
    "name": "Own ship"
   },
   "other": {
    "name": "Other ship"
   },
   "steps": [
    {
     "line": 1,
     "show": "start"
    },
    {
     "line": 1,
     "show": "bearing"
    },
    {
     "line": 2,
     "show": "lights"
    },
    {
     "line": 3,
     "show": "alter"
    }
   ]
  }
 },
 {
  "topic": "Safety procedure",
  "title": "Entering an enclosed space",
  "lines": [
   "A permit is signed before anyone goes in.",
   "The space is isolated and ventilated.",
   "The air is tested before entry and while inside.",
   "An attendant stays at the entrance throughout, and the air is tested again inside."
  ],
  "spec": {
   "form": "steps",
   "tone": "teal",
   "say": "Nobody enters before the permit, isolation, ventilation, an air test and an attendant are in place.",
   "steps": [
    {
     "line": 1,
     "is": "permit",
     "do": "Permit signed"
    },
    {
     "line": 2,
     "is": "padlock",
     "do": "Isolate the space"
    },
    {
     "line": 2,
     "is": "fan",
     "do": "Ventilate"
    },
    {
     "line": 3,
     "is": "detector",
     "do": "Test the air",
     "read": "O₂ 21 %"
    },
    {
     "line": 4,
     "is": "attendant",
     "do": "Attendant at the entrance"
    },
    {
     "line": 4,
     "is": "manhole",
     "do": "Enter, keep testing"
    }
   ]
  }
 },
 {
  "topic": "IT security",
  "title": "Keep the networks apart",
  "lines": [
   "Segregation is one of the most effective ways to stop a cyber incident.",
   "OT should be physically separate from IT and public networks.",
   "Firewalls and switches between segments; separate VLANs.",
   "A wireless network is treated as uncontrolled."
  ],
  "spec": {
   "form": "zones",
   "hull": true,
   "wall": "Firewall",
   "say": "Walls between the networks keep malware from a crew laptop out of the engine control.",
   "zones": [
    {
     "id": "ot",
     "name": "OT",
     "tone": "orange",
     "things": [
      {
       "is": "engine",
       "name": "Main engine"
      },
      {
       "is": "screen",
       "name": "Alarm system"
      }
     ]
    },
    {
     "id": "it",
     "name": "Office IT",
     "tone": "blue",
     "things": [
      {
       "is": "pc",
       "name": "Office PC"
      },
      {
       "is": "server",
       "name": "File server"
      }
     ]
    },
    {
     "id": "crew",
     "name": "Crew Wi-Fi",
     "tone": "violet",
     "things": [
      {
       "is": "laptop",
       "name": "Crew laptop"
      },
      {
       "is": "wifi",
       "name": "Access point"
      }
     ]
    }
   ],
   "steps": [
    {
     "line": 1
    },
    {
     "line": 1,
     "bug": "crew",
     "tag": {
      "ot": "Engine hit too"
     }
    },
    {
     "line": 2,
     "walls": true
    },
    {
     "line": 3,
     "bug": "crew"
    },
    {
     "line": 4,
     "mark": "crew",
     "tag": {
      "crew": "Treat as untrusted"
     }
    }
   ]
  }
 },
 {
  "topic": "Engine-room systems",
  "title": "Engine data: from sensor to shore",
  "lines": [
   "Sensors send readings to local controllers.",
   "The alarm and monitoring system gathers them and raises alarms.",
   "Control systems act; maintenance data is synchronised with the office.",
   "Remote monitoring sends chosen readings ashore."
  ],
  "spec": {
   "form": "path",
   "say": "An engine reading travels from the sensor to the alarm system and out to the office ashore.",
   "steps": [
    {
     "line": 1,
     "go": "s>c"
    },
    {
     "line": 2,
     "go": "c>a",
     "tag": {
      "a": "Screens and alarms"
     }
    },
    {
     "line": 4,
     "go": "a>f>v>o",
     "tag": {
      "o": "Maker or company"
     }
    },
    {
     "line": 4,
     "mark": "f",
     "back": "The way out is a way in",
     "tag": {
      "f": "Also a way in"
     }
    }
   ],
   "things": [
    {
     "id": "s",
     "is": "sensor",
     "name": "Oil temp sensor",
     "tone": "orange"
    },
    {
     "id": "c",
     "is": "controller",
     "name": "Local controller",
     "tone": "orange"
    },
    {
     "id": "a",
     "is": "screen",
     "name": "Alarm system",
     "tone": "orange"
    },
    {
     "id": "f",
     "is": "firewall",
     "name": "Firewall"
    },
    {
     "id": "v",
     "is": "vsat",
     "name": "Satellite link"
    },
    {
     "id": "o",
     "is": "office",
     "name": "Office ashore",
     "tone": "slate"
    }
   ],
   "links": [
    "s>c>a>f>v>o"
   ]
  }
 },
 {
  "topic": "Project management",
  "title": "From a change request to a decision",
  "lines": [
   "Every change request is assessed for cost, time and risk.",
   "Within budget: the project manager approves it.",
   "Over budget: the sponsor decides.",
   "Either way, the plan is updated."
  ],
  "spec": {
   "form": "path",
   "tone": "violet",
   "say": "A small change is approved by the project manager; a big one goes to the sponsor first.",
   "things": [
    {
     "id": "r",
     "is": "change",
     "name": "Change request",
     "tone": "violet"
    },
    {
     "id": "m",
     "is": "manager",
     "name": "Project manager",
     "tone": "blue"
    },
    {
     "id": "d",
     "is": "decision",
     "name": "Within budget?",
     "tone": "orange"
    },
    {
     "id": "s",
     "is": "sponsor",
     "name": "Sponsor",
     "tone": "rose"
    },
    {
     "id": "p",
     "is": "plan",
     "name": "Updated plan",
     "tone": "teal"
    }
   ],
   "links": [
    "r>m>d",
    "d>p:Yes",
    "d>s:No",
    "s>p"
   ],
   "steps": [
    {
     "line": 1,
     "go": "r>m",
     "tag": {
      "m": "Cost, time, risk"
     }
    },
    {
     "line": 2,
     "go": "m>d>p",
     "tag": {
      "p": "Small change"
     }
    },
    {
     "line": 3,
     "clear": true,
     "go": "r>m>d>s",
     "back": "The other branch",
     "tag": {
      "s": "Big change"
     }
    },
    {
     "line": 4,
     "go": "s>p"
    }
   ]
  }
 },
 {
  "topic": "Communications",
  "title": "Ship-to-shore connections",
  "lines": [
   "GEO satellite: wide cover, each answer takes longer.",
   "LEO satellites: nearer and moving, a shorter delay.",
   "Mobile network: quick and cheap near the coast, out of reach far from land."
  ],
  "spec": {
   "form": "options",
   "say": "Far from land only satellites reach; a low orbit answers faster.",
   "options": [
    {
     "is": "satellite",
     "name": "GEO satellite",
     "tone": "blue"
    },
    {
     "is": "constellation",
     "name": "LEO satellites",
     "tone": "teal"
    },
    {
     "is": "mast",
     "name": "Mobile mast",
     "tone": "violet"
    }
   ],
   "qualities": [
    {
     "name": "Reach",
     "values": [
      3,
      3,
      1
     ],
     "words": [
      "Wide",
      "Wide",
      "Near coast"
     ]
    },
    {
     "name": "Delay",
     "values": [
      3,
      1,
      1
     ],
     "low": true,
     "words": [
      "Longer",
      "Shorter",
      "Short"
     ]
    }
   ],
   "steps": [
    {
     "line": 1,
     "show": 1,
     "race": 1
    },
    {
     "line": 2,
     "show": 2,
     "race": 1,
     "tag": {
      "1": "Answers sooner"
     }
    },
    {
     "line": 3,
     "show": 2,
     "pick": 2,
     "tag": {
      "2": "Only near land"
     }
    },
    {
     "line": 4,
     "show": 2
    }
   ]
  }
 },
 {
  "topic": "Meteorology (a new subject)",
  "title": "A falling barometer",
  "lines": [
   "Read the barometer every three hours.",
   "A fall of 3.6 to 6 hPa in three hours is \"falling quickly\".",
   "A fast fall warns of strong wind coming."
  ],
  "spec": {
   "form": "amounts",
   "say": "The faster the pressure falls in three hours, the stronger the wind to expect.",
   "x": {
    "name": "Time",
    "unit": "h"
   },
   "y": {
    "name": "Pressure",
    "unit": "hPa"
   },
   "series": [
    {
     "name": "Pressure",
     "tone": "blue",
     "pts": [
      [
       0,
       1013
      ],
      [
       3,
       1012
      ],
      [
       6,
       1009
      ],
      [
       9,
       1003
      ],
      [
       12,
       997
      ]
     ]
    }
   ],
   "scale": {
    "name": "Fall in 3 hours",
    "bands": [
     {
      "to": 1.5,
      "name": "Slowly"
     },
     {
      "to": 3.5,
      "name": "Falling"
     },
     {
      "to": 6,
      "name": "Quickly"
     },
     {
      "to": 99,
      "name": "Very rapidly"
     }
    ]
   },
   "steps": [
    {
     "line": 1,
     "upto": 3,
     "span": [
      0,
      3
     ]
    },
    {
     "line": 2,
     "upto": 9,
     "span": [
      6,
      9
     ]
    },
    {
     "line": 3,
     "upto": 12,
     "span": [
      9,
      12
     ],
     "tag": "Expect strong wind"
    }
   ]
  }
 },
 {
  "topic": "IT course M03 s03",
  "title": "Explore: open each device",
  "lines": [
   "A small ship's network is drawn on the screen: router, firewall, two switches, an access point, a server, three PCs.",
   "Tap a device and say aloud what it does before the label shows.",
   "Then follow one cable from a crew PC to the link to shore: which devices does the data pass, in which order?"
  ],
  "spec": {
   "form": "path",
   "say": "A crew PC reaches shore through the switch, the firewall, the router and the satellite link.",
   "steps": [
    {
     "line": 1
    },
    {
     "line": 2,
     "mark": [
      "sw",
      "fw"
     ],
     "tag": {
      "fw": "What does it do?"
     }
    },
    {
     "line": 3,
     "go": "pc>sw>fw>rt>v",
     "tag": {
      "v": "Out to shore"
     }
    }
   ],
   "things": [
    {
     "id": "pc",
     "is": "pc",
     "name": "Crew PC"
    },
    {
     "id": "ap",
     "is": "wifi",
     "name": "Access point"
    },
    {
     "id": "srv",
     "is": "server",
     "name": "File server"
    },
    {
     "id": "sw",
     "is": "switch",
     "name": "Switch"
    },
    {
     "id": "fw",
     "is": "firewall",
     "name": "Firewall"
    },
    {
     "id": "rt",
     "is": "router",
     "name": "Router"
    },
    {
     "id": "v",
     "is": "vsat",
     "name": "Link to shore"
    }
   ],
   "links": [
    "pc>sw",
    "ap>sw",
    "srv>sw",
    "sw>fw>rt>v"
   ]
  }
 },
 {
  "topic": "IT course M03 s09",
  "title": "IT, OT and IoT",
  "lines": [
   "IT refers to computer-based systems focused on the use of data as information (IMO).",
   "OT uses data to control or watch a physical process: IMO's example is the main engine's oil temperature sent to the control room.",
   "BIMCO: Industrial IoT is the application of instrumentation and connected sensors and other devices to machinery and vehicles.",
   "Vulnerabilities in OT systems may increase the operational safety risks of ships that may jeopardize the safety of both crew and passengers."
  ],
  "spec": {
   "form": "zones",
   "say": "IT handles information, OT runs a physical process, IoT connects sensors on machinery.",
   "zones": [
    {
     "id": "it",
     "name": "IT",
     "tone": "blue",
     "things": [
      {
       "is": "pc",
       "name": "Office PC"
      },
      {
       "is": "server",
       "name": "Mail server"
      }
     ]
    },
    {
     "id": "ot",
     "name": "OT",
     "tone": "orange",
     "things": [
      {
       "is": "engine",
       "name": "Main engine"
      },
      {
       "is": "screen",
       "name": "Control-room screen"
      }
     ]
    },
    {
     "id": "iot",
     "name": "IoT",
     "tone": "violet",
     "things": [
      {
       "is": "sensor",
       "name": "Connected sensor"
      },
      {
       "is": "globe",
       "name": "Maker online"
      }
     ]
    }
   ],
   "steps": [
    {
     "line": 1,
     "mark": "it",
     "tag": {
      "it": "Information"
     }
    },
    {
     "line": 2,
     "mark": "ot",
     "tag": {
      "ot": "A physical process"
     }
    },
    {
     "line": 3,
     "mark": "iot",
     "tag": {
      "iot": "Sensors on machinery"
     }
    },
    {
     "line": 4,
     "mark": "ot",
     "back": "OT is where safety is at risk",
     "tag": {
      "ot": "Safety at risk"
     }
    }
   ]
  }
 },
 {
  "topic": "IT course M03 s11",
  "title": "Scenario: what is wrong with this drawing?",
  "lines": [
   "A previous officer's sketch shows the control-room workstation on a switch that also serves a mess-room wall socket. A visitor plugs in a laptop that carries malware.",
   "One cable joins two zones that should be apart."
  ],
  "spec": {
   "form": "path",
   "say": "One cable joins the mess-room socket to the control-room switch, so a visitor's laptop reaches OT.",
   "things": [
    {
     "id": "lp",
     "is": "laptop",
     "name": "Visitor laptop",
     "tone": "violet"
    },
    {
     "id": "so",
     "is": "socket",
     "name": "Mess-room socket",
     "tone": "violet"
    },
    {
     "id": "sw",
     "is": "switch",
     "name": "Shared switch"
    },
    {
     "id": "ws",
     "is": "pc",
     "name": "Control-room PC",
     "tone": "orange"
    }
   ],
   "links": [
    "lp>so>sw>ws"
   ],
   "steps": [
    {
     "line": 1
    },
    {
     "line": 1,
     "bug": "lp>so>sw>ws",
     "tag": {
      "ws": "Malware reaches OT"
     }
    },
    {
     "line": 2,
     "wrong": "so>sw",
     "mark": "sw",
     "back": "Where the fault is",
     "tag": {
      "sw": "Two zones, one switch"
     }
    }
   ]
  }
 },
 {
  "topic": "IT course M03 s12",
  "title": "Bridge systems share data",
  "lines": [
   "In this example arrangement, sensors send data to the systems that use it: GNSS gives position and time; the gyro compass gives heading.",
   "In this example arrangement, radar and ARPA, AIS and ECDIS take data from them and add their own.",
   "IEC 61162 is the series of standards for digital interfaces of maritime navigation and radiocommunication equipment.",
   "In this example arrangement, one sensor feeds many systems, so one failure shows up in several places at once."
  ],
  "spec": {
   "form": "path",
   "say": "Two sensors feed many bridge systems.",
   "steps": [
    {
     "line": 1
    },
    {
     "line": 2,
     "go": [
      "gnss>rd",
      "gnss>ais",
      "gnss>ec"
     ],
     "tag": {
      "gnss": "Position and time"
     }
    },
    {
     "line": 3,
     "go": [
      "gy>rd",
      "gy>ais",
      "gy>ec",
      "gy>cn"
     ],
     "tag": {
      "gy": "Heading"
     }
    },
    {
     "line": 4,
     "mark": "gy",
     "back": "One sensor feeds them all",
     "tag": {
      "gy": "One feeds four"
     }
    }
   ],
   "things": [
    {
     "id": "gnss",
     "is": "gnss",
     "name": "GNSS",
     "tone": "teal"
    },
    {
     "id": "gy",
     "is": "gyro",
     "name": "Gyro compass",
     "tone": "teal"
    },
    {
     "id": "rd",
     "is": "radar",
     "name": "Radar / ARPA"
    },
    {
     "id": "ais",
     "is": "ais",
     "name": "AIS"
    },
    {
     "id": "ec",
     "is": "ecdis",
     "name": "ECDIS"
    },
    {
     "id": "cn",
     "is": "conning",
     "name": "Conning display"
    }
   ],
   "links": [
    "gnss>rd",
    "gnss>ais",
    "gnss>ec",
    "gy>rd",
    "gy>ais",
    "gy>ec",
    "gy>cn"
   ]
  }
 },
 {
  "topic": "IT course M03 s13",
  "title": "Predict: the gyro compass stops sending",
  "lines": [
   "The ship is under way; the gyro compass stops sending heading, nothing else fails.",
   "In this example arrangement, the data lines from the gyro lead to radar and ARPA, the conning display and other systems that use heading."
  ],
  "spec": {
   "form": "path",
   "say": "When the gyro stops, every system it feeds loses heading.",
   "steps": [
    {
     "line": 1,
     "go": [
      "gnss>rd",
      "gnss>ais",
      "gnss>ec",
      "gy>rd",
      "gy>ais",
      "gy>ec",
      "gy>cn"
     ]
    },
    {
     "line": 2,
     "fail": "gy",
     "back": "The source fails",
     "tag": {
      "gy": "Stops sending"
     }
    }
   ],
   "things": [
    {
     "id": "gnss",
     "is": "gnss",
     "name": "GNSS",
     "tone": "teal"
    },
    {
     "id": "gy",
     "is": "gyro",
     "name": "Gyro compass",
     "tone": "teal"
    },
    {
     "id": "rd",
     "is": "radar",
     "name": "Radar / ARPA"
    },
    {
     "id": "ais",
     "is": "ais",
     "name": "AIS"
    },
    {
     "id": "ec",
     "is": "ecdis",
     "name": "ECDIS"
    },
    {
     "id": "cn",
     "is": "conning",
     "name": "Conning display"
    }
   ],
   "links": [
    "gnss>rd",
    "gnss>ais",
    "gnss>ec",
    "gy>rd",
    "gy>ais",
    "gy>ec",
    "gy>cn"
   ]
  }
 },
 {
  "topic": "IT course M03 s15",
  "title": "Predict: where does a new reading go?",
  "lines": [
   "A new fuel-oil treatment unit is fitted. Its controller measures the oil temperature of the unit.",
   "The watch wants the reading on the control-room screen, and the superintendent wants it ashore."
  ],
  "spec": {
   "form": "path",
   "say": "A new unit's reading joins the same route to the control room and ashore.",
   "things": [
    {
     "id": "u",
     "is": "controller",
     "name": "New fuel unit",
     "tone": "green",
     "hidden": true
    },
    {
     "id": "a",
     "is": "screen",
     "name": "Alarm system",
     "tone": "orange"
    },
    {
     "id": "f",
     "is": "firewall",
     "name": "Firewall"
    },
    {
     "id": "v",
     "is": "vsat",
     "name": "Satellite link"
    },
    {
     "id": "o",
     "is": "office",
     "name": "Office ashore",
     "tone": "slate"
    }
   ],
   "links": [
    "u>a>f>v>o"
   ],
   "steps": [
    {
     "line": 1,
     "add": "u",
     "tag": {
      "u": "New reading"
     }
    },
    {
     "line": 2,
     "go": "u>a>f>v>o",
     "tag": {
      "o": "Superintendent"
     }
    }
   ]
  }
 },
 {
  "topic": "IT course M03 s22",
  "title": "Two faults: what do they share?",
  "lines": [
   "Fault A: one office PC has no link light. The cable tester shows a wire broken inside the plug.",
   "Fault B: every PC on one switch has lost the link to shore. Every light on the switch is on; the firewall's uplink light is dark."
  ],
  "spec": {
   "form": "path",
   "say": "Both faults are a broken link; where it breaks decides who loses shore.",
   "things": [
    {
     "id": "p1",
     "is": "pc",
     "name": "Office PC 1"
    },
    {
     "id": "p2",
     "is": "pc",
     "name": "Office PC 2"
    },
    {
     "id": "sw",
     "is": "switch",
     "name": "Switch"
    },
    {
     "id": "fw",
     "is": "firewall",
     "name": "Firewall"
    },
    {
     "id": "v",
     "is": "vsat",
     "name": "Link to shore"
    }
   ],
   "links": [
    "p1>sw",
    "p2>sw",
    "sw>fw>v"
   ],
   "steps": [
    {
     "line": 1,
     "cut": "p1>sw",
     "tag": {
      "p1": "Fault A"
     }
    },
    {
     "line": 2,
     "clear": true,
     "cut": "fw>v",
     "tag": {
      "fw": "Fault B"
     }
    },
    {
     "line": 2,
     "cut": [
      "p1>sw",
      "fw>v"
     ],
     "tag": {
      "p1": "One PC",
      "fw": "Every PC"
     }
    }
   ]
  }
 },
 {
  "topic": "IT course M03 s23",
  "title": "Worked example: a PC with no network",
  "lines": [
   "The crew-mess PC has no network → Start with the lights, not the settings",
   "Read the switch port's light → Dark: no link",
   "Test the patch cable with the tester → One wire shows broken",
   "Swap in a good cable → Link light on, PC online",
   "Write the fix down and tell shore → Device, symptom, test, fix, time"
  ],
  "spec": {
   "form": "steps",
   "tone": "blue",
   "say": "Start with the lights, test the cable, swap it, log it.",
   "steps": [
    {
     "line": 1,
     "is": "pc",
     "do": "No network",
     "read": "Crew-mess PC"
    },
    {
     "line": 2,
     "is": "switch",
     "do": "Read the port light",
     "read": "Dark: no link"
    },
    {
     "line": 3,
     "is": "tester",
     "do": "Test the cable",
     "read": "1 wire broken"
    },
    {
     "line": 4,
     "is": "cable",
     "do": "Fit a good cable",
     "read": "Link light on"
    },
    {
     "line": 5,
     "is": "document",
     "do": "Log it, tell shore"
    }
   ]
  }
 },
 {
  "topic": "IT course - layers",
  "title": "Everything rests on the layer below",
  "lines": [
   "A report is the top of a stack: hardware, the operating system, the program, the data.",
   "A request goes down the stack and the answer comes back up.",
   "If the operating system fails, nothing above it works - however good the program is."
  ],
  "spec": {
   "form": "layers",
   "say": "Each layer works only while the one below it works.",
   "layers": [
    {"id": "hw", "is": "server", "name": "Hardware", "note": "Server, disks"},
    {"id": "os", "is": "pc", "name": "Operating system", "note": "Windows, Linux"},
    {"id": "app", "is": "screen", "name": "Program", "note": "Maintenance system"},
    {"id": "rep", "is": "document", "name": "Report", "note": "Monthly running hours"}
   ],
   "steps": [
    {"line": 1, "show": 1},
    {"line": 1, "show": 4},
    {"line": 2, "go": "down"},
    {"line": 3, "fail": "os", "tag": {"os": "Update failed"}}
   ]
  }
 },
 {
  "topic": "IT course - timeline",
  "title": "A ransomware morning, hour by hour",
  "lines": [
   "08:10 - an officer opens an invoice e-mail and its attachment.",
   "09:30 - files on the shared drive start to change their names.",
   "10:05 - the alarm is raised; the PC is unplugged from the network.",
   "14:00 - the files are restored from the offline backup."
  ],
  "spec": {
   "form": "timeline",
   "say": "The malware ran unseen for almost two hours; unplugging and the backup ended it.",
   "events": [
    {"id": "open", "at": "08:10", "is": "document", "name": "Attachment opened"},
    {"id": "enc", "at": "09:30", "is": "malware", "name": "Files encrypted"},
    {"id": "alarm", "at": "10:05", "is": "screen", "name": "Alarm raised"},
    {"id": "plug", "at": "10:20", "is": "cable", "name": "PC unplugged"},
    {"id": "back", "at": "14:00", "is": "server", "name": "Restored from backup"}
   ],
   "steps": [
    {"line": 1, "upto": 1},
    {"line": 2, "upto": 2},
    {"line": 3, "upto": 4, "gap": ["open", "alarm"]},
    {"line": 4, "upto": 5, "mark": "back", "tag": {"back": "Offline copy"}}
   ]
  }
 },
 {
  "topic": "Marine engineering - cycle",
  "title": "The engine's HT cooling loop",
  "lines": [
   "The pump drives the cooling water through the engine.",
   "The hot water leaves the engine for the thermostatic valve.",
   "The valve sends part of it through the cooler and the rest past it.",
   "The mixed water returns to the pump, and round again."
  ],
  "spec": {
   "form": "cycle",
   "say": "The HT water goes round: pump, engine, thermostatic valve, cooler, and back to the pump.",
   "centre": "HT water",
   "stages": [
    {"id": "pump", "is": "cooling pump", "name": "HT pump"},
    {"id": "eng", "is": "diesel engine", "name": "Engine"},
    {"id": "valve", "is": "thermostatic valve", "name": "Thermostatic valve"},
    {"id": "cool", "is": "ht cooler", "name": "HT cooler"}
   ],
   "steps": [
    {"line": 1, "at": "eng"},
    {"line": 2, "at": "valve"},
    {"line": 3, "at": "cool", "tag": {"valve": "Part bypasses"}},
    {"line": 4, "round": true}
   ]
  }
 },
 {
  "topic": "Project management - cycle",
  "title": "Plan, do, check, act",
  "lines": [
   "Plan the change and how you will measure it.",
   "Do it on a small scale first.",
   "Check the results against the plan.",
   "Act: keep what worked, then plan the next round."
  ],
  "spec": {
   "form": "cycle",
   "say": "Improvement is a loop: plan, do, check, act, and round again.",
   "centre": "Every month",
   "stages": [
    {"id": "plan", "is": "plan", "name": "Plan"},
    {"id": "do", "is": "person", "name": "Do"},
    {"id": "check", "is": "check", "name": "Check"},
    {"id": "act", "is": "change", "name": "Act"}
   ],
   "steps": [
    {"line": 1, "at": "plan"},
    {"line": 2, "at": "do"},
    {"line": 3, "at": "check", "tag": {"check": "Against the plan"}},
    {"line": 4, "at": "act"},
    {"line": 4, "round": true}
   ]
  }
 },
 {
  "topic": "Project management - tree",
  "title": "Breaking down a dry-dock refit",
  "lines": [
   "The whole project is one refit.",
   "It breaks into hull, engine and safety work.",
   "Each breaks into work packages someone can own.",
   "Adding up the packages gives the effort for each part and the whole."
  ],
  "spec": {
   "form": "tree",
   "say": "A work breakdown splits the whole into parts, and parts into packages that add up.",
   "unit": "days",
   "root": {"name": "Dry-dock refit", "is": "ship", "parts": [
    {"id": "hull", "name": "Hull", "is": "tank", "parts": [{"name": "Blast hull", "value": 3}, {"name": "Paint hull", "value": 4}]},
    {"id": "eng", "name": "Engine", "is": "engine", "parts": [{"name": "Overhaul", "value": 6}, {"name": "Test run", "value": 1}, {"name": "Change filters", "value": 1}]},
    {"id": "safe", "name": "Safety", "is": "padlock", "parts": [{"name": "Service liferafts", "value": 1}, {"name": "Fire system check", "value": 2}]}
   ]},
   "steps": [
    {"line": 1, "show": 1},
    {"line": 2, "show": 2},
    {"line": 3, "show": 3, "mark": "eng"},
    {"line": 4, "sum": true, "tag": {"eng": "Largest part"}}
   ]
  }
 },
 {
  "topic": "IT security - matrix",
  "title": "Rating the risks",
  "lines": [
   "Each risk is rated by how likely it is and how bad it would be.",
   "A phishing e-mail is likely, and its harm can be severe.",
   "A stolen laptop and a failed disk sit lower.",
   "After crew training, phishing becomes less likely."
  ],
  "spec": {
   "form": "matrix",
   "say": "Likelihood times impact places each risk; a control moves it to a safer cell.",
   "x": "Impact",
   "y": "Likelihood",
   "heat": true,
   "cols": ["Minor", "Serious", "Severe"],
   "rows": ["Likely", "Possible", "Rare"],
   "items": [
    {"id": "ph", "name": "Phishing", "at": ["Severe", "Likely"]},
    {"id": "lap", "name": "Stolen laptop", "at": ["Serious", "Possible"]},
    {"id": "disk", "name": "Failed disk", "at": ["Serious", "Rare"]}
   ],
   "steps": [
    {"line": 1},
    {"line": 2, "show": "ph", "cell": ["Severe", "Likely"]},
    {"line": 3, "show": ["lap", "disk"]},
    {"line": 4, "move": {"ph": ["Severe", "Rare"]}, "tag": {"ph": "After training"}}
   ]
  }
 },
 {
  "topic": "Project management - matrix",
  "title": "Who does what: a RACI chart",
  "lines": [
   "R does the work, A answers for it, C is asked, I is told.",
   "The project manager answers for the plan.",
   "Every task has exactly one A."
  ],
  "spec": {
   "form": "matrix",
   "say": "A RACI chart names who does, who answers, who is asked and who is told for each task.",
   "x": "Role",
   "y": "Task",
   "cols": ["Sponsor", "Project manager", "Chief engineer", "Crew"],
   "rows": ["Approve budget", "Write the plan", "Overhaul engine", "Safety briefing"],
   "cells": [["A", "R", "C", "I"], ["C", "A", "R", "I"], ["I", "A", "R", "C"], ["I", "A", "C", "R"]],
   "steps": [
    {"line": 1},
    {"line": 2, "col": 2},
    {"line": 3, "row": 3}
   ]
  }
 },
 {
  "topic": "Project management - gantt",
  "title": "A refit schedule and its critical path",
  "lines": [
   "Dock the ship, then blast and paint the hull; the valves are overhauled at the same time.",
   "Sea trials start when both are finished.",
   "The longest chain of tasks is the critical path; the valves have float.",
   "Spare parts arrive five days late: the valves use up their float and the end moves two days."
  ],
  "spec": {
   "form": "gantt",
   "say": "Code works out each task's dates, its float and the critical path from the durations and the order.",
   "start": "2026-03-02",
   "tasks": [
    {"id": "dock", "name": "Dock the ship", "days": 1},
    {"id": "blast", "name": "Blast hull", "days": 2, "after": "dock"},
    {"id": "paint", "name": "Paint hull", "days": 4, "after": "blast"},
    {"id": "valve", "name": "Overhaul valves", "days": 3, "after": "dock"},
    {"id": "trial", "name": "Sea trials", "milestone": true, "after": ["paint", "valve"]}
   ],
   "steps": [
    {"line": 1, "upto": 4},
    {"line": 2, "upto": 5},
    {"line": 3, "critical": true},
    {"line": 4, "delay": {"valve": 5}, "tag": {"valve": "Parts late"}}
   ]
  }
 },
 {
  "topic": "Project management - chart",
  "title": "Earned value: planned, earned, spent",
  "lines": [
   "The plan says how much work should be done each week, in money.",
   "Earned value is the work actually done, priced at the plan.",
   "Actual cost is what was spent; spent above earned means over budget.",
   "At this rate the project will finish above its budget."
  ],
  "spec": {
   "form": "chart",
   "say": "Comparing planned value, earned value and actual cost shows a project behind and over budget.",
   "x": {"name": "Week"},
   "y": {"name": "Cost", "unit": "k€"},
   "limit": {"value": 100, "name": "Budget"},
   "series": [
    {"id": "pv", "name": "Planned value", "short": "PV", "pts": [[0, 0], [1, 8], [2, 18], [3, 32], [4, 48], [5, 62], [6, 76], [7, 88], [8, 100]]},
    {"id": "ev", "name": "Earned value", "short": "EV", "pts": [[0, 0], [1, 6], [2, 14], [3, 25], [4, 37], [5, 48]]},
    {"id": "ac", "name": "Actual cost", "short": "AC", "pts": [[0, 0], [1, 7], [2, 17], [3, 31], [4, 45], [5, 58]]},
    {"id": "eac", "name": "Forecast", "short": "EAC", "pts": [[5, 58], [6, 72], [7, 87], [8, 104], [9, 121]]}
   ],
   "steps": [
    {"line": 1, "show": 1},
    {"line": 2, "show": 2},
    {"line": 3, "show": 3, "gap": ["ev", "ac", 5]},
    {"line": 4, "show": 4, "tag": "Over budget"}
   ]
  }
 },
 {
  "topic": "Navigation - screen",
  "title": "The bridge console",
  "lines": [
   "The radar shows the ships and the coast around you.",
   "The ECDIS shows your position on the electronic chart.",
   "Each screen has its own keypad and trackball.",
   "A second radar stands by for when the first one fails."
  ],
  "spec": {
   "form": "screen",
   "say": "A bridge console: two radars, the ECDIS between them, a keypad and trackball under each.",
   "img": "demo-img/ecdis_bridge.jpg",
   "credit": "Michael Krahe, CC BY-SA 4.0, Wikimedia Commons",
   "callouts": [
    {"at": [0.3, 0.38], "name": "Radar", "note": "Ships and coast"},
    {"at": [0.57, 0.3], "name": "ECDIS", "note": "Position on the chart", "box": [0.47, 0.17, 0.68, 0.43]},
    {"at": [0.46, 0.62], "name": "Keypad and trackball"},
    {"at": [0.75, 0.25], "name": "Second radar", "note": "Stands by"}
   ],
   "steps": [
    {"line": 1, "show": 1},
    {"line": 2, "show": 2},
    {"line": 3, "show": 3},
    {"line": 4, "show": 4, "tag": "Stand-by"}
   ]
  }
 },
 {
  "topic": "Gas as fuel - map",
  "title": "Where the LNG fuel system sits",
  "lines": [
   "An LNG-fuelled ferry: none of its fuel system shows from outside.",
   "The bunkering station: LNG comes on board here.",
   "The LNG fuel tank stores the fuel as a cold liquid.",
   "The gas valve unit holds the last valves before the engine.",
   "The vent mast takes relief valve gas high above the deck."
  ],
  "spec": {
   "form": "map",
   "map": "lng_ferry",
   "say": "An LNG-fuelled ferry: where each part of its fuel system sits, and what each looks like.",
   "spots": [
    {"at": "bunker", "name": "Bunkering station", "note": "Road tanker, quay side", "img": "demo-img/bergensfjord_lng_truck_bunkering.jpg", "credit": "Tholme, CC BY-SA 4.0, Wikimedia Commons", "box": [0.558, 0.531, 0.842, 0.816]},
    {"at": "tank", "name": "LNG fuel tank", "note": "On the open deck", "img": "demo-img/viking_grace_lng_fuel_tanks.jpg", "credit": "Falk2, CC BY-SA 4.0, Wikimedia Commons", "box": [0.125, 0.188, 0.483, 0.963]},
    {"at": "tcs", "name": "Tank connection space", "take": "Its door and signs, then the tank end with its valves"},
    {"at": "prep", "name": "Fuel preparation room", "take": "The vaporiser and the heater, with their pipe labels"},
    {"at": "gvu", "name": "Gas valve unit", "take": "The enclosure door and its signs, then the valves inside"},
    {"at": "pipe", "name": "Double-walled pipe", "take": "A run of it in the engine room, with its label"},
    {"at": "engine", "name": "Dual-fuel engine", "take": "The engine from the walkway, the gas pipe coming in"},
    {"at": "vent", "name": "Vent mast", "take": "The mast from the weather deck, the deck in the frame"}
   ],
   "steps": [
    {"line": 1},
    {"line": 2, "mark": 1},
    {"line": 3, "mark": 2},
    {"line": 4, "mark": 5},
    {"line": 5, "mark": 8}
   ]
  }
 }
];
