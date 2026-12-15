# Dockside Stanier drive

[dockside-stanier.txt](dockside-stanier.txt) records the two endpoints used for the live AI driving test on Xbox Series build 1.0.2.1 under WinMac. The first line contains the Stanier's hexadecimal model key, starting heading in radians, and cruise speed in metres per second. The first and last XYZ positions are the teleport point and the AI destination. The intervening `via` and `score` positions follow the observed road and are used only for measurement. The captured finish heading was 2.34528 radians. Arrival is based on distance alone.

## Reproduce the drive

For a manual run, launch with `WINMAC_TRAFFIC_DENSITY=0` and verify the startup population line reports `traffic density 0`. The AI-drive runner sets this automatically.

Use a gameplay session with a working ViceHook script tick and a Stanier with the player in the driver's seat. The fresh-session test used a free-roam save that restored the player on foot, spawned the Stanier nearby, and seated the player before moving the occupied vehicle. In the ViceHook console, run this first block and let the car settle for two seconds.

```text
SET_CLOCK_TIME 12 0 0 false
PAUSE_CLOCK true false
SET_ENTITY_COORDS veh -2141.59 -5678.58 5.74 false false false false -1.0
SET_ENTITY_HEADING veh 2.23792
SET_VEHICLE_FORWARD_SPEED veh 0.0 false
```

Confirm `GET_CLOCK_HOURS` returns 12 and `GET_CLOCK_MINUTES` returns 0. Check the start with `GET_ENTITY_COORDS veh false` and `GET_ENTITY_HEADING veh`. The entity returned by `GET_PED_IN_VEHICLE_SEAT veh -1` should match `PLAYER_PED_ID`. Then issue the same single destination and driving style used in the live runs.

```text
TASK_VEHICLE_DRIVE_TO_COORD me veh -2757.40 -6302.57 5.99 15.0 1 0 786603 7.5 -1.0
SET_DRIVE_TASK_DRIVING_STYLE me 786603
SET_DRIVE_TASK_CRUISE_SPEED me 15.0
```

Log positions from departure. Start scoring when the car crosses the road at **(−2272.32, −5744.24, 4.69)** in the direction of travel. The plugin detects the first sample across the line perpendicular to the incoming road segment, inside the 15 m corridor. This leaves roughly 146 m of unscored driving after teleportation. Only full Metal reporting intervals after the crossing contribute to the score.

For the manual arrival check, sample vehicle XYZ about every two seconds. Count arrival when the car is within 10 m of the finish in 3D and the player is still the driver. At arrival, run `CLEAR_PED_TASKS me false false` followed by `SET_VEHICLE_FORWARD_SPEED veh 0.0 false`. Check the clock again and release it with `PAUSE_CLOCK false false` from the same console, including after an aborted run. For unattended use, ViceHook also reads these commands from an updated `ViceConsole.run` beside its DLL and writes results to `ViceConsole.log`.

The AI followed the road between the endpoints without intermediate waypoints. Both runs covered about 904 m and took 83.3 s and 90.4 s, respectively, with different stops. A corridor check for this scenario should follow the driven road. A 15 m corridor along the straight line between the endpoints would reject the tested route.
