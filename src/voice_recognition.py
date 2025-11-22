# Voice recognition helpers for ShimaRin.

"""Voice recognition helpers for ShimaRin.

This module provides small, testable functions to perform speech-to-text
from the microphone or from an audio file using the `speech_recognition`
library. Keep I/O and logic separate so callers (and tests) can stub I/O.

Functions:
- recognize_from_microphone(...)
- recognize_from_file(...)

Example:
	>>> from src.voice_recognition import recognize_from_microphone
	>>> text = recognize_from_microphone()
	>>> print(text)

"""

import logging
import time
import os
import sys
import contextlib
from typing import Optional

import speech_recognition as sr

logger = logging.getLogger(__name__)



def list_microphones() -> list:
	"""Return a list of available microphone names (strings).

	Useful to show to the user when selecting a device index.
	"""

	try:
		return sr.Microphone.list_microphone_names()
	except Exception:
		# If the underlying system has no audio support, return empty list
		return []


def recognize_from_microphone(
	timeout: Optional[float] = 5.0,
	phrase_time_limit: Optional[float] = 10.0,
	language: str = "en-US",
	energy_threshold: Optional[int] = 300,
	adjust_duration: float = 1.0,
	retries: int = 1,
	retry_delay: float = 0.5,
	microphone_index: Optional[int] = None,
) -> str:
	"""Capture audio from the microphone and return recognized text.

	Adds simple retry behaviour to improve robustness.

	Args:
		timeout: seconds to wait for phrase to start.
		phrase_time_limit: seconds for the phrase.
		language: language tag for recognition.
		energy_threshold: optional starting energy threshold.
		adjust_duration: seconds to calibrate ambient noise.
		retries: number of attempts to try before failing.
		retry_delay: seconds to wait between retries.
		microphone_index: specific microphone index to use (None = auto-detect).

	Returns:
		Recognized text on success.

	Raises:
		RuntimeError when no speech was captured or recognition failed after retries.
	"""

	recognizer = sr.Recognizer()
	# allow library to adapt to ambient noise
	recognizer.dynamic_energy_threshold = True
	if energy_threshold is not None:
		recognizer.energy_threshold = energy_threshold  # Fixed typo: was 'energy_threshld'

	attempt = 0
	last_exc = None
	while attempt < max(1, retries):
		attempt += 1
		try:
			# Use specific microphone if index provided, otherwise use default
			if microphone_index is not None:
				mic = sr.Microphone(device_index=microphone_index)
			else:
				mic = sr.Microphone()
				
			with mic as source:
				logger.debug("Adjusting for ambient noise (%.1fs)", adjust_duration)
				recognizer.adjust_for_ambient_noise(source, duration=adjust_duration)
				logger.info("Listening on microphone (attempt %d/%d)...", attempt, retries)
				audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)

			# recognition step
			try:
				text = recognizer.recognize_google(audio, language=language)
				logger.debug("Recognized text: %s", text)
				return text
			except sr.UnknownValueError:
				last_exc = RuntimeError("Could not understand audio (speech unintelligible)")
				logger.warning("Attempt %d: speech unintelligible", attempt)
			except sr.RequestError as e:
				# unrecoverable API error
				raise RuntimeError(f"Speech recognition service error: {e}")

		except sr.WaitTimeoutError:
			last_exc = RuntimeError("No speech detected within timeout")
			logger.warning("Attempt %d: no speech detected within timeout", attempt)
		except Exception as e:
			# Handle specific microphone errors
			logger.error(f"Microphone error on attempt {attempt}: {e}")
			last_exc = RuntimeError(f"Microphone error: {e}")

		# retry delay
		if attempt < retries:
			time.sleep(retry_delay)

	# exhausted retries
	if last_exc:
		raise last_exc
	raise RuntimeError("Unknown error during recognition")


def recognize_from_file(file_path: str, language: str = "en-US") -> str:
	"""Transcribe a WAV/AIFF/FLAC audio file using the default recognizer.

	Args:
		file_path: path to an audio file readable by `speech_recognition.AudioFile`.
		language: language tag for the recognizer (default: 'en-US').

	Returns:
		The recognized text string.

	Raises:
		RuntimeError: on unintelligible speech or recognition service errors.
	"""

	recognizer = sr.Recognizer()
	try:
		with sr.AudioFile(file_path) as source:
			logger.debug("Reading audio file %s", file_path)
			audio = recognizer.record(source)

		try:
			text = recognizer.recognize_google(audio, language=language)
			logger.debug("Recognized from file: %s", text)
			return text
		except sr.UnknownValueError:
			raise RuntimeError("Could not understand audio in file (speech unintelligible)")
		except sr.RequestError as e:
			raise RuntimeError(f"Speech recognition service error: {e}")
	except FileNotFoundError:
		raise RuntimeError(f"Audio file not found: {file_path}")
	except Exception as e:
		raise RuntimeError(f"Error reading audio file: {e}")


__all__ = [
	"recognize_from_microphone",
	"recognize_from_file",
]


if __name__ == "__main__":
	# Simple CLI example to allow quick manual testing. Use with a mic attached.
	# Suppress ALSA errors by redirecting stderr
	logging.basicConfig(level=logging.INFO)
	
	# Only show microphone list if explicitly requested (e.g., for debugging)
	# This prevents unnecessary calls to list_microphones() by default
	if "--list-mics" in sys.argv:
		print("Available microphones:")
		microphones = list_microphones()
		for i, mic_name in enumerate(microphones):
			print(f"  {i}: {mic_name}")
		
		if not microphones:
			print("No microphones found!")
		else:
			print(f"Found {len(microphones)} microphone(s)")
	
	try:
		print("Please speak now (Ctrl-C to cancel).")
		result = recognize_from_microphone()
		print("Recognized:", result)
	except KeyboardInterrupt:
		print("Cancelled by user")
	except Exception as exc:
		print("Error:", exc)