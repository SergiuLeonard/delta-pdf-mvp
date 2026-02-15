import tkinter as tk
from tkinter import simpledialog
from PIL import Image, ImageTk
import json
import os

class DeltaSelector:
    def __init__(self, image_path):
        self.root = tk.Tk()
        self.root.title("Delta PDF Selector - MVP")

        self.img = Image.open(image_path)

        self.canvas = tk.Canvas(
            self.root,
            width=self.img.width,
            height=self.img.height
        )
        self.canvas.pack()

        self.photo = ImageTk.PhotoImage(self.img)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)

        self.start_x = None
        self.start_y = None
        self.rect_id = None
        self.deltas = []

        self.canvas.bind("<Button-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        self.status = tk.Label(
            self.root,
            text="Drag → Type text → JSON auto-saved",
            bg="yellow"
        )
        self.status.pack(fill=tk.X)

    def on_press(self, event):
        self.start_x = event.x
        self.start_y = event.y
        if self.rect_id:
            self.canvas.delete(self.rect_id)

    def on_drag(self, event):
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y,
            event.x, event.y,
            outline="red",
            width=2
        )

    def on_release(self, event):
        end_x, end_y = event.x, event.y

        x1 = min(self.start_x, end_x) / self.img.width
        x2 = max(self.start_x, end_x) / self.img.width
        y1 = min(self.start_y, end_y) / self.img.height
        y2 = max(self.start_y, end_y) / self.img.height

        # Convert to DCS bottom-left
        dcs_x = x1
        dcs_y = 1 - y2
        dcs_w = x2 - x1
        dcs_h = y2 - y1

        text = simpledialog.askstring("Insert text", "Text:")
        if not text:
            return

        delta = {
            "id": str(len(self.deltas) + 1),
            "ts": len(self.deltas) + 1,
            "page": 0,
            "op": "replace",
            "bbox": [
                round(dcs_x, 4),
                round(dcs_y, 4),
                round(dcs_w, 4),
                round(dcs_h, 4)
            ],
            "content": {
                "type": "text",
                "value": text
            },
            "style": {
                "size": round(dcs_h * 0.3, 4),
                "baseline": 0.65,
                "color": "#000000"
            }
        }

        self.deltas.append(delta)
        self.save()

    def save(self):
        doc = {
            "spec": "1.0",
            "source": {
                "phash": "dummy",
                "pages": 1,
                "dcs": "normalized"
            },
            "deltas": self.deltas
        }

        with open("delta_generated.json", "w") as f:
            json.dump(doc, f, indent=2)

        self.status.config(
            text=f"{len(self.deltas)} deltas saved → delta_generated.json"
        )

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    if not os.path.exists("output.png"):
        print("Run main.py first to generate output.png")
        exit(1)

    app = DeltaSelector("output.png")
    app.run()
