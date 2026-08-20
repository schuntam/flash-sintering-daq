import sys
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

project_root = Path(__file__).resolve().parent.parent

if len(sys.argv) > 1:
    filepath = Path(sys.argv[1])
else:
    filepath = project_root / "data" / "sample_trial.csv"

if not filepath.exists():
    print(f"Error: {filepath} not found.")
    sys.exit(1)

df = pd.read_csv(filepath)

# Sintering event window trimming
v_col = "Power Supply Voltage (AIN2) [V]"
i_col = "Power Supply Current (AIN3) [V]"

sintering_mask = (df[v_col] < 400.0) & (df[i_col] > 0.1)
sintering_indices = df.index[sintering_mask].tolist()

if sintering_indices:
    event_start_idx = sintering_indices[0]
    event_end_idx = sintering_indices[-1]

    time_step = df["Time (s)"].iloc[1] - df["Time (s)"].iloc[0]
    samples_per_sec = int(round(1.0 / time_step)) if time_step > 0 else 500
    buffer_samples = int(0.2 * samples_per_sec)

    start_idx = max(0, event_start_idx - buffer_samples)
    end_idx = min(len(df), event_end_idx + buffer_samples)

    df = df.iloc[start_idx:end_idx].copy()
    df["Time (s)"] = df["Time (s)"] - df["Time (s)"].iloc[0]

# Rolling average filter
window_size = 50
smoothed_cols = [
    "IsoBlock Voltage (AIN1) [V]",
    "Power Supply Voltage (AIN2) [V]",
    "IsoBlock Current (AIN0) [V]",
    "Power Supply Current (AIN3) [V]"
]

for col in smoothed_cols:
    df[f"{col}_Smoothed"] = df[col].rolling(window=window_size, center=True).mean()

# Dual-axis visualization
fig, ax1 = plt.subplots(figsize=(10, 6))

ax1.plot(df["Time (s)"], df["IsoBlock Voltage (AIN1) [V]"], color='red', linewidth=1.0, alpha=0.4, label='IsoBlock Actual (Raw)')
ax1.plot(df["Time (s)"], df["Power Supply Voltage (AIN2) [V]_Smoothed"], color='darkred', linewidth=2.0, label='EA Voltage (Smoothed)')
ax1.set_xlabel("Time (s)", fontsize=11, fontweight='bold')
ax1.set_ylabel("Voltage (V)", color='darkred', fontsize=11, fontweight='bold')
ax1.tick_params(axis='y', labelcolor='darkred')
ax1.grid(True, linestyle='--', alpha=0.6)

ax2 = ax1.twinx()
ax2.plot(df["Time (s)"], df["IsoBlock Current (AIN0) [V]"], color='blue', linewidth=1.0, alpha=0.4, label='IsoBlock Current (Raw)')
ax2.plot(df["Time (s)"], df["Power Supply Current (AIN3) [V]_Smoothed"], color='navy', linewidth=2.0, label='EA Current (Smoothed)')
ax2.set_ylabel("Current Signal (Raw V)", color='navy', fontsize=11, fontweight='bold')
ax2.tick_params(axis='y', labelcolor='navy')

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", framealpha=0.9)

plt.title("Laser Flash Sintering: Process Run", fontsize=13, fontweight='bold')
plt.tight_layout()

# Save output to docs/
docs_dir = project_root / "docs"
docs_dir.mkdir(exist_ok=True)
out_path = docs_dir / "sample_plot.png"
plt.savefig(out_path, dpi=300, bbox_inches='tight')
print(f"Generated: {out_path}")
plt.show()