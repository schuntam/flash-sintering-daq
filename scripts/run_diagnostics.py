import sys
from labjack import ljm


def run_diagnostics():
    handle = None
    try:
        handle = ljm.openS("T8", "ANY", "ANY")
        info = ljm.getHandleInfo(handle)
        conn = "USB" if info[1] == 1 else "Network"
        print(f"Device: T8 (S/N: {info[2]}) via {conn}")

        names = ["AIN0_RANGE", "AIN1_RANGE", "AIN2_RANGE", "AIN3_RANGE", "STREAM_RESOLUTION_INDEX"]
        values = [9.6, 9.6, 11.0, 11.0, 3]
        ljm.eWriteNames(handle, len(names), names, values)

        pins = ["AIN0", "AIN1", "AIN2", "AIN3"]
        readings = ljm.eReadNames(handle, len(pins), pins)

        print("\nAnalog Inputs:")
        for pin, val in zip(pins, readings):
            scaled = ""
            if pin == "AIN0":
                scaled = f" -> {val * 200.0:6.1f} V (IsoBlock x200)"
            elif pin == "AIN2":
                scaled = f" -> {val * 50.0:6.1f} V (EA Supply x50)"
            print(f"  {pin}: {val:8.5f} V{scaled}")

        print("\nStatus: Ready")

    except ljm.LJMError as e:
        print(f"LJM Error: {e}", file=sys.stderr)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
    finally:
        if handle is not None:
            ljm.close(handle)


if __name__ == "__main__":
    run_diagnostics()