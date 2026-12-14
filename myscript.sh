#!/bin/bash –l

nohup python3 python_examples/particles2D.py > CAM.log 2>&1

#setsid bash myscript.sh &
#kill -- -$(pgrep -f "myscript.sh" | head -n 1)

