"""PS-10 pump station wrapper (GIVEN, exercise 2.3). Manual chapter 7."""
from .link import LidylLink


class PS10Mine(LidylLink):

    def open_communication_shutter(self):
        self.open()
        self.query("*IDN?")  # check that the device is there

    def close_communication_shutter(self):
        self.close()

    def set_shutter(self, open_: bool) -> None:
        self.command("SHUT OPEN" if open_ else "SHUT CLOSE")

    def shutter_open(self) -> bool:
        return self.query("SHUT?") == "OPEN"

    def set_chopper(self, on: bool):
        self.command("CHOP ON" if on else "CHOP OFF")

    def chopper_on(self) -> bool:
        return self.query("CHOP?") == "ON"

    def set_attenuation(self, percent: float):
        self.command(f"ATT {percent:.1f}")

    def get_attenuation(self) -> float:
        return float(self.query("ATT?"))

    def pump_wavelength_nm(self) -> float:
        return float(self.query("PUMP:WL?"))
