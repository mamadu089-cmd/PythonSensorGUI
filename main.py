import serial
import time
import threading
import tkinter as tk
from collections import deque

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

running = False
new_data = False

ser = serial.Serial('COM7',9600, timeout=1)

ax_data = deque(maxlen=100)
ay_data = deque(maxlen=100)
az_data = deque(maxlen=100)

def read_serial():
    while True:
        if not running:
            time.sleep(0.05)
            continue
        else:
            try:
                line = ser.readline().decode(errors='ignore').strip()
                if not line:
                    continue
                parts = line.split()

                if len(parts) == 6:
                    try:
                        ax, ay, az, gx, gy, gz = map(int, parts)

                        global new_data
                        ax_data.append(ax)
                        ay_data.append(ay)
                        az_data.append(az)
                        new_data = True
                    except ValueError:
                        print("Invalid data",parts)
            except Exception as e:
                print("error reading the serial:",e)

threading.Thread(target=read_serial,daemon=True).start()

root = tk.Tk()
root.title("UART Live Plot")

fig, axis = plt.subplots()
line_ax, = axis.plot([], [], label="AX")
line_ay, = axis.plot([], [], label="AY")
line_az, = axis.plot([], [], label="AZ")

axis.legend()

canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack()

axis.set_ylim(-20000,20000)
axis.set_xlim(0, 100)
axis.set_title("Accelerometer Data")
axis.set_xlabel("Samples")
axis.set_ylabel("Value")
axis.grid(True)
status_label = tk.Label(root, text="Stopped")
status_label.pack()

btn_frame = tk.Frame(root)
btn_frame.pack()

def start_reading():
    global running
    if not running:
        ser.reset_input_buffer()
        ax_data.clear()
        ay_data.clear()
        az_data.clear()
        running = True
        status_label.config(text="Running")

def stop_reading():
    global running
    running = False
    status_label.config(text="Stopped")

start_btn = tk.Button(btn_frame, text="Start", command=start_reading)
start_btn.pack(side="left")

stop_btn = tk.Button(btn_frame, text="Stop", command=stop_reading)
stop_btn.pack(side="left")

def update_plot():
    global new_data
    if running and new_data:
        new_data = False
        ax_copy = list(ax_data)
        ay_copy = list(ay_data)
        az_copy = list(az_data)

        ax_smooth = moving_average(ax_copy)
        ay_smooth = moving_average(ay_copy)
        az_smooth = moving_average(az_copy)
        x = range(len(ax_smooth))

        line_ax.set_data(x, ax_smooth)
        line_ay.set_data(x, ay_smooth)
        line_az.set_data(x, az_smooth)

        canvas.draw_idle()

    root.after(50, update_plot)

def on_closing():
    global running
    running = False
    time.sleep(0.1)
    ser.close()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_closing)

def moving_average(data, window=5):
    if len(data) < window:
        return list(data)
    result = []
    for i in range(len(data)):
        start = max(0, i - window + 1)
        result.append(sum(data[start:i+1]) / (i - start + 1))
    return result

update_plot()
root.mainloop()