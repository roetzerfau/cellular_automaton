#!/bin/bash –l

nohup python3 python_examples/particles3D.py > CAM3D_plate.log 2>&1

#setsid bash myscript.sh &
#kill -- -$(pgrep -f "myscript.sh" | head -n 1)

