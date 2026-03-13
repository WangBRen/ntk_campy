"""
Trigger nexus
"""

import logging

def ImportTrigger(params):
	if params["triggerController"] == "Arduino" or params["triggerController"] == "arduino":
		import campy.trigger.arduino as trigger
	elif params["triggerController"] == "None" or params["triggerController"] == "none":
		import campy.trigger.arduino as trigger
	else:
		print('The microcontroller you have selected is not supported.')
	return trigger


def StartTriggers(systems, params):
	if params["cameraTrigger"] == "Arduino":
		# Import arduino module and find serial port
		from campy.trigger import arduino
		port = arduino.FindArduino()
		# Open serial port and return serial object
		systems["trigger"] = arduino.OpenSerial(port)
		print("Opened Arduino trigger on port {}.".format(port))
	return systems


def SendStartCommand(systems):
	"""Sends the start signal to the trigger system."""
	if "trigger" in systems:
		from campy.trigger import arduino
		arduino.WriteSerial(systems["trigger"], "S")
		print("Sent start command to Arduino.")


def StopTriggers(systems, params):
	if params["startArduino"]:
		if params["triggerController"] != "None":
			trigger = ImportTrigger(params)
			trigger.StopTriggers(systems)