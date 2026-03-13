"""
CamPy: Python-based multi-camera recording software.
Integrates machine vision camera APIs with ffmpeg real-time compression.
Outputs one MP4 video file and metadata files for each camera

"campy" is the main console. 
User inputs are loaded from config yaml file using a command line interface (CLI) 
configurator parses the config arguments (and default params) into "params" dictionary.
configurator assigns params to each camera stream in the "cam_params" dictionary.
	* Camera index is set by "cameraSelection".
	* If param is string, it is applied to all cameras.
	* If param is list of strings, it is assigned to each camera, ordered by camera index.
Camera streams are acquired and encoded in parallel using multiprocessing.

Usage: 
campy-acquire ./configs/campy_config.yaml
"""

import os, time, sys, logging, threading, queue
from collections import deque
import multiprocessing as mp
from functools import partial
from campy import writer, display, configurator
from campy.trigger import trigger
from campy.cameras import unicam
from campy.utils.utils import HandleKeyboardInterrupt

def OpenSystems():
	# Configure parameters
	params = configurator.ConfigureParams()

	# Load Camera Systems and Devices
	systems = unicam.LoadSystems(params)
	systems = unicam.GetDeviceList(systems, params)

	# Start camera triggers if configured
	systems = trigger.StartTriggers(systems, params)

	return systems, params


def CloseSystems(systems, params):
	trigger.StopTriggers(systems, params)
	unicam.CloseSystems(systems, params)


def AcquireOneCamera(n_cam, barrier, all_cameras_ready_event):
	# Initialize param dictionary for this camera stream
	cam_params = configurator.ConfigureCamParams(systems, params, n_cam)

	# Initialize queues for display, video writer, and stop messages
	dispQueue = deque([], 2)
	writeQueue = deque()
	stopReadQueue = deque([],1)
	stopWriteQueue = deque([],1)

	# Start grabbing frames ("producer" thread)
	threading.Thread(
		target = unicam.GrabFrames,
		daemon = True,
		args = (cam_params, writeQueue, dispQueue, stopReadQueue, stopWriteQueue, barrier, all_cameras_ready_event),
		).start()

	# Start video file writer (main "consumer" process)
	writer.WriteFrames(cam_params, writeQueue, stopReadQueue, stopWriteQueue)


def Main():
	with HandleKeyboardInterrupt():
		# Create synchronization tools
		barrier = mp.get_context("spawn").Barrier(params["numCams"])
		all_cameras_ready_event = mp.get_context("spawn").Event()

		# Create a partial function with the barrier and event arguments
		pool_func = partial(AcquireOneCamera, barrier=barrier, all_cameras_ready_event=all_cameras_ready_event)

		# Acquire cameras in parallel
		pool = mp.get_context("spawn").Pool(params["numCams"])
		pool.map_async(pool_func, range(params["numCams"]))

		# Wait until the last camera process signals that all are ready
		print("Main process is waiting for all cameras to be ready...")
		all_cameras_ready_event.wait()

		# Now, wait for the user to manually press 'S' to start the trigger
		print("\nALL CAMERAS ARE READY AND WAITING.")
		print("Press 'S' and then Enter to start the hardware trigger...")
		while True:
			if input().strip().upper() == 'S':
				break
		
		print("Start command sent!")
		# Now, send the start command to the trigger
		trigger.SendStartCommand(systems)

		# Wait for the pool to finish
		pool.close()
		pool.join()

	CloseSystems(systems, params)

# Open systems, creates global 'systems' and 'params' variables
systems, params = OpenSystems()