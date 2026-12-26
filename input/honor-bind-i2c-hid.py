#!/usr/bin/env python3
"""Workaround for Linux 7.4 i2c-qcom-geni dynamic timeout regression (02d9f7b8).

Commit 02d9f7b8 lowered the timeout for bare 1-byte I2C reads from HZ (1000 ms)
to I2C_TIMEOUT_MIN_USEC = 300000 (300 ms). On the Honor MagicBook Art 14
(X1E80100), the keyboard (1-003a, 049F:5343) and touchpad (2-005d, 35CC:0104)
clock-stretch i2c_smbus_read_byte() in i2c_hid_probe_address() for ~500 ms, so
both fail to probe with -ETIMEDOUT -> -ENXIO.

Setting I2C_TIMEOUT = 100 (1000 ms) via ioctl sets adap->user_timeout, which
i2c_update_timeout() always honors over the 300 ms floor.
"""
import fcntl
import os
import subprocess
import time

I2C_TIMEOUT = 0x0702  # linux/i2c-dev.h
TIMEOUT_10MS = 100    # 100 * 10 ms = 1000 ms

subprocess.run(["modprobe", "i2c-dev"], check=False)

for bus in ("/dev/i2c-1", "/dev/i2c-2"):
    for _ in range(20):
        if os.path.exists(bus):
            break
        time.sleep(0.1)
    if os.path.exists(bus):
        fd = os.open(bus, os.O_RDWR)
        try:
            fcntl.ioctl(fd, I2C_TIMEOUT, TIMEOUT_10MS)
        finally:
            os.close(fd)

for dev in ("1-003a", "2-005d"):
    drv_link = f"/sys/bus/i2c/devices/{dev}/driver"
    if os.path.exists(f"/sys/bus/i2c/devices/{dev}") and not os.path.exists(drv_link):
        with open("/sys/bus/i2c/drivers/i2c_hid_of/bind", "w") as f:
            f.write(dev)
