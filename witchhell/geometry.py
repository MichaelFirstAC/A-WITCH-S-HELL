import math


def angle_between(src, dst):
    """Degrees (0-360, counter-clockwise, y-up) pointing from src to dst."""
    return math.degrees(math.atan2(-(dst[1] - src[1]), dst[0] - src[0])) % 360
