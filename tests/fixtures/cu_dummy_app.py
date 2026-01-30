import tkinter as tk
import time

root = tk.Tk()
root.title("ReadyPlayer1 Dummy App")
label = tk.Label(root, text="Press keys")
label.pack(padx=20, pady=20)

start = time.time()


def tick():
    elapsed = time.time() - start
    label.config(text=f"t={elapsed:.1f}")
    root.after(200, tick)


root.after(200, tick)
root.mainloop()
