LENGTH = {"m": 1.0, "cm": 100.0, "ft": 1 / 0.3048, "yd": 1 / 0.9144}
AREA = {
    "m²": 1.0,
    "ft²": 1 / 0.3048**2,
    "yd²": 1 / 0.9144**2,
    "ha": 0.0001,
    "acre": 1 / 4046.8564224,
    "km²": 1e-6,
}
VOLUME = {"m³": 1.0, "ft³": 1 / 0.3048**3, "yd³": 1 / 0.9144**3, "L": 1000.0}
DEFAULT = ("m", "m²", "m³")


def convert(key, value, units):
    if value is None:
        return None
    length_unit, area_unit, volume_unit = units
    return value * (
        VOLUME[volume_unit]
        if key.endswith("_m3")
        else AREA[area_unit]
        if key.endswith("_m2")
        else LENGTH[length_unit]
        if key.endswith("_dh_m")
        else 1
    )


def display_key(key, units):
    length_unit, area_unit, volume_unit = units
    return (
        key[:-3] + "_" + volume_unit
        if key.endswith("_m3")
        else key[:-3] + "_" + area_unit
        if key.endswith("_m2")
        else key[:-2] + "_" + length_unit
        if key.endswith("_dh_m")
        else key
    )
