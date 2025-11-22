#!/usr/bin/env python3
"""ShimaRin main entrypoint.

This file contains a tiny run flow that demonstrates using the
`src.voice_recognition` helpers. Keep the runtime simple — further
orchestration (TTS, AI) should be placed under `src/`.
"""

import argparse
import logging
from typing import Optional

from src.voice_recognition import list_microphones, recognize_from_microphone


def main(argv: Optional[list] = None) -> None:
	logging.basicConfig(level=logging.INFO)
	logger = logging.getLogger("shimarin")

	parser = argparse.ArgumentParser(description="Run ShimaRin voice capture demo")
	parser.add_argument("--list-mics", action="store_true", help="List available microphone devices and exit")
	parser.add_argument("--mic-index", type=int, default=None, help="Device index to use for microphone (see --list-mics)")
	parser.add_argument("--timeout", type=float, default=5.0, help="Seconds to wait for phrase to start")
	parser.add_argument("--phrase-time-limit", type=float, default=10.0, help="Max seconds for phrase")
	parser.add_argument("--retries", type=int, default=1, help="Number of attempts before giving up")
	args = parser.parse_args(argv)

	if args.list_mics:
		mics = list_microphones()
		if not mics:
			print("No microphone devices found")
		else:
			for i, name in enumerate(mics):
				print(i, name)
		return

	logger.info("Starting ShimaRin (voice assistant)")
	try:
		text = recognize_from_microphone(
			timeout=args.timeout,
			phrase_time_limit=args.phrase_time_limit,
			retries=args.retries,
			microphone_index=args.mic_index,
		)
		logger.info("Recognized: %s", text)
		print(text)
	except Exception as exc:
		logger.exception("Recognition failed")
		print("Error:", exc)


if __name__ == "__main__":
	main()

