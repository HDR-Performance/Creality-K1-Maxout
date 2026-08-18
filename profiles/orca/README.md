# OrcaSlicer setup for Maxout Developer Image 0.1

The first developer image uses standard Klipper/Moonraker interfaces and does not require Creality Print. Start with OrcaSlicer's K1 Max machine dimensions and connect its device URL to the printer's Mainsail/Moonraker address.

Use this machine start G-code:

```gcode
M140 S[bed_temperature_initial_layer_single]
M104 S[first_layer_temperature]
START_PRINT EXTRUDER_TEMP=[first_layer_temperature] BED_TEMP=[bed_temperature_initial_layer_single]
```

Use this machine end G-code:

```gcode
END_PRINT
```

Enable object labeling in OrcaSlicer. Maxout enables Moonraker object processing and KAMP uses those object boundaries for adaptive meshing, Smart Park, and the adaptive purge line.

These snippets are an initial compatibility target, not a tuned material profile. Acceleration, flow, pressure advance, temperatures, and maximum volumetric speed require separate validated profiles for each nozzle and material.
