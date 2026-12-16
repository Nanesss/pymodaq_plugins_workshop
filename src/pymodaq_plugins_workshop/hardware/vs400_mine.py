"""VS-400 spectrometer wrapper (GIVEN, exercise 2.4). Manual chapter 6.

The wrapper returns the raw payload of the binary frame; decoding it is YOUR job
(see parse_frame in daq_1Dviewer_VS400Mine.py).
"""
import numpy as np

from .link import LidylLink


class VS400Mine(LidylLink):

    def open_communication(self):
        self.open()
        self.query("*IDN?")  # check that the device is there

    def calibration(self) -> np.ndarray:
        coefs = [float(c) for c in self.query("CAL:COEF?").split(",")]
        p = np.arange(int(self.query("PIX?")), dtype=float)
        return sum(c * p ** k for k, c in enumerate(coefs))

    def set_integration_ms(self, ms: float):
        self.command(f"ACQ:INT {ms:g}")

    def set_averages(self, n: int):
        self.command(f"ACQ:AVG {int(n)}")

    def set_mode(self, mode: str):
        self.command(f"ACQ:MODE {mode}")

    def snap_raw(self) -> bytes:
        """Blocking acquisition; returns the block payload (header + data + CRC), without the '#nnn' prefix."""
        return self.query_block("ACQ:SNAP?", timeout=60.0)

   

    def status_idle(self) -> bool:
        """Returns True if the device is idle (not acquiring)."""
        return self.query("*OPC?") == "1"


    def acquire_raw(self) -> bytes:
        """Non-blocking acquisition; returns the block payload (header + data + CRC), without the '#nnn' prefix."""
        self.command("ACQ:START")
        return self.query_block("ACQ:FRAME?", timeout=60.0)

    def acquire_int_avg_raw(self, integration_time: float, averages: int, mode: str = "single") -> bytes:
        """Non-blocking acquisition; returns the block payload (header + data + CRC), without the '#nnn' prefix."""
        self.command(f"ACQ:INT {integration_time:g}")
        self.command(f"ACQ:AVG {averages:d}")
        self.command(f"ACQ:MODE {mode}")
        self.command("ACQ:START")
        return self.query_block("ACQ:FRAME?", timeout=60.0)

    def identify_bool(self) -> bool:
        """Returns True if the device is present and responds to *IDN?"""
        try:
            self.query("*IDN?", timeout=1.0)
            return True
        except (ConnectionError, TimeoutError):
            return False

    def close_communication(self):
        self.close()

    def abort_acquisition(self):
        """Abort any ongoing acquisition."""
        self.command("ACQ:ABORT")

    def dark(self):
        """Acquire a dark spectrum (blocking)."""
        self.command("DARK:ACQ")

    def clear_dark(self):
        """Clear the dark spectrum."""
        self.command("DARK:CLEAR")

    def substract_dark(self, state: str = "OFF"):
        """Enable or disable dark spectrum subtraction on the spectrometer controller."""
        normalized = state.upper()
        if normalized not in ("ON", "OFF"):
            raise ValueError(f"State must be 'ON' or 'OFF', got {state!r}")
        self.command(f"DARK:SUB {normalized}")

    def subtract_dark_plugin(self, state: str = "OFF"):
        """Enable or disable dark spectrum subtraction on the spectrometer controller."""
        normalized = state.upper()
        if normalized not in ("ON", "OFF"):
            raise ValueError(f"State must be 'ON' or 'OFF', got {state!r}")

        if normalized == "ON":
             self.dark()
        self.substract_dark(state=normalized)
            
  