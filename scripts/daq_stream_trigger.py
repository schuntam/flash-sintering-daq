from collections import deque
import re
import sys
import time
from labjack import ljm
import matplotlib.pyplot as plt
import pandas as pd

time_data, ain0_data, ain1_data, ain2_data, ain3_data = [], [], [], [], []
handle = None

try:
    handle = ljm.openS("T8", "ANY", "ANY")
    print("Connected to LabJack T8.")

    aNames = ["AIN0_RANGE", "AIN1_RANGE", "AIN2_RANGE", "AIN3_RANGE", "STREAM_RESOLUTION_INDEX"]
    aValues = [11.0, 11.0, 11.0, 11.0, 3]
    ljm.eWriteNames(handle, len(aNames), aNames, aValues)

    aScanListNames = ["AIN0", "AIN1", "AIN2", "AIN3"]
    numAddresses = len(aScanListNames)
    aScanList, aTypes = ljm.namesToAddresses(numAddresses, aScanListNames)

    scanRate = 1000
    scansPerRead = int(scanRate / 2)

    print("\n--- Arm Power Supply ---")
    ljm.eReadName(handle, "FIO0")
    print("1. Set voltage/current limits on EA Power Supply.")
    print("2. Press green 'ON' button on front panel.")
    input("Press ENTER when output is ON/Armed...")

    ljm.eWriteName(handle, "FIO0", 0)

    print("\n--- Ready ---")
    input("Press ENTER to start...")

    ljm.eReadName(handle, "FIO0")
    print("Power supply enabled. Settling 2.0s...")
    time.sleep(2.0)

    try:
        actualScanRate = ljm.eStreamStart(handle, scansPerRead, numAddresses, aScanList, scanRate)
    except ljm.LJMError as e:
        if e.errorCode == 203:
            actualScanRate = scanRate
        else:
            raise e

    print(f"Sampling at {actualScanRate} Hz. Waiting for trigger event...")

    total_scans = 0
    recording_active = False
    baseline_v = None

    buffer_capacity = int(2.0 * actualScanRate)
    history_buffer = deque(maxlen=buffer_capacity)

    while True:
        ret = ljm.eStreamRead(handle)
        aData = ret[0] if isinstance(ret, tuple) else ret

        batch_ain0 = aData[0::numAddresses]
        batch_ain1 = aData[1::numAddresses]
        batch_ain2 = aData[2::numAddresses]
        batch_ain3 = aData[3::numAddresses]

        if baseline_v is None:
            baseline_v = (sum(batch_ain1) / len(batch_ain1)) * 200.0

        for i in range(len(batch_ain0)):
            current_time = total_scans / actualScanRate
            total_scans += 1

            v_iso = batch_ain1[i] * 200.0
            c_iso = batch_ain0[i]
            c_ea = batch_ain3[i]

            sample_tuple = (current_time, batch_ain0[i], batch_ain1[i], batch_ain2[i], batch_ain3[i])

            if not recording_active:
                history_buffer.append(sample_tuple)

                current_spike = (c_iso > 0.65) or (c_ea > 0.65)
                voltage_drop = (v_iso < 0.80 * baseline_v) if baseline_v > 50 else False

                if current_spike or voltage_drop:
                    recording_active = True
                    print("\nTrigger met. Capturing pre-buffer and streaming...")

                    for hist_item in history_buffer:
                        time_data.append(hist_item[0])
                        ain0_data.append(hist_item[1])
                        ain1_data.append(hist_item[2])
                        ain2_data.append(hist_item[3])
                        ain3_data.append(hist_item[4])

            if recording_active:
                time_data.append(current_time)
                ain0_data.append(batch_ain0[i])
                ain1_data.append(batch_ain1[i])
                ain2_data.append(batch_ain2[i])
                ain3_data.append(batch_ain3[i])

except KeyboardInterrupt:
    print("\nStopping acquisition...")

except Exception as e:
    print(f"\nError: {e}")

finally:
    if handle is not None:
        try:
            ljm.eWriteName(handle, "FIO0", 0)
            ljm.eStreamStop(handle)
            ljm.close(handle)
            print("Stream stopped and device closed.")
        except Exception as e:
            print(f"Error during cleanup: {e}")

if len(time_data) > 0:
    raw_name = input("\nEnter run name: ").strip() or "Laser_Flash_Sintering"
    base_name = re.sub(r'[/\\:*?"<>|]', '_', raw_name.replace(".csv", "").replace(".png", ""))

    csv_file = f"{base_name}.csv"
    png_file = f"{base_name}.png"

    ea_voltage_corrected = [(val * 50.0) + 5.0 for val in ain2_data]
    ea_current_corrected = [val * (0.8 / 0.7) for val in ain3_data]

    df = pd.DataFrame({
        "Time (s)": time_data,
        "IsoBlock Voltage (AIN1) [V]": [val * 200.0 for val in ain1_data],
        "IsoBlock Current (AIN0) [V]": ain0_data,
        "Power Supply Voltage (AIN2) [V]": ea_voltage_corrected,
        "Power Supply Current (AIN3) [V]": ea_current_corrected,
    })

    window_size = int(actualScanRate * 0.05)
    df["Power Supply Voltage (AIN2) [V] Smooth"] = df["Power Supply Voltage (AIN2) [V]"].rolling(
        window=window_size, center=True, min_periods=1
    ).mean()
    df["Power Supply Current (AIN3) [V] Smooth"] = df["Power Supply Current (AIN3) [V]"].rolling(
        window=window_size, center=True, min_periods=1
    ).mean()

    df["Time (s)"] = df["Time (s)"] - df["Time (s)"].iloc[0]
    df.to_csv(csv_file, index=False)
    print(f"Saved: {csv_file}")

    fig, ax1 = plt.subplots(figsize=(10, 6))
    l1 = ax1.plot(df["Time (s)"], df["IsoBlock Voltage (AIN1) [V]"], color="red", lw=0.6, alpha=0.8, label="IsoBlock Voltage (AIN1)")
    l2 = ax1.plot(df["Time (s)"], df["Power Supply Voltage (AIN2) [V] Smooth"], color="darkred", lw=1.5, ls="--", label="EA Supply Voltage (Filtered)")

    ax1.set_xlabel("Time (s)")
    ax1.set_ylabel("Voltage (V)", color="red")
    ax1.set_ylim(bottom=-10, top=550)

    ax2 = ax1.twinx()
    l3 = ax2.plot(df["Time (s)"], df["IsoBlock Current (AIN0) [V]"], color="blue", lw=0.5, alpha=0.8, label="IsoBlock Current (AIN0)")
    l4 = ax2.plot(df["Time (s)"], df["Power Supply Current (AIN3) [V] Smooth"], color="navy", lw=1.5, ls="--", label="EA Supply Current (Filtered)")

    ax2.set_ylabel("Current Signal", color="blue")

    lines = l1 + l2 + l3 + l4
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper center", bbox_to_anchor=(0.5, 0.98), ncol=2)

    plt.title(base_name)
    ax1.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()
    plt.savefig(png_file, dpi=300)
    plt.show()