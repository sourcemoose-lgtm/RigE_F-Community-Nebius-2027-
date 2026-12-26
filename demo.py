"""Small interactive competition demo. Launch with the bpy_env Python."""
import json
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from nebius_diagnostics import HERE, diagnose, request_guidance, save_report, synthetic_rig


def main():
    root = tk.Tk()
    root.title("RigE_F | Nebius competition demo")
    root.geometry("1040x690")
    root.minsize(820, 530)
    frame = ttk.Frame(root, padding=20)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="RigE_F", font=("Segoe UI", 25, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Rig diagnostics / Nebius Token Factory", font=("Segoe UI", 12)).pack(anchor="w")
    status = tk.StringVar(value="Load a rig or run the clearly labelled synthetic test.")
    ttk.Label(frame, textvariable=status, wraplength=950).pack(anchor="w", pady=(12, 8))
    actions = ttk.Frame(frame)
    actions.pack(fill="x", pady=(0, 12))
    columns = ("severity", "armature", "bone", "measurement", "finding")
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=9)
    for key, label, width in zip(columns, ("Severity", "Armature", "Bone", "Length", "Finding"), (80, 150, 150, 85, 280)):
        tree.heading(key, text=label)
        tree.column(key, width=width, minwidth=60)
    tree.pack(fill="both", expand=True)
    tree.tag_configure("High", foreground="#b42318")
    tree.tag_configure("Review", foreground="#9a5800")
    ttk.Label(frame, text="AI guidance", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(16, 4))
    output = tk.Text(frame, wrap="word", height=10, font=("Segoe UI", 10), state="disabled")
    output.pack(fill="both", expand=True)
    current = None
    current_data = None
    busy = False

    def show_text(text):
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", text)
        output.configure(state="disabled")

    def show_report(report):
        nonlocal current
        current = report
        for item in tree.get_children():
            tree.delete(item)
        # Put flags first, with successful length checks available below them.
        for f in sorted(report["findings"], key=lambda f: f["severity"] == "None"):
            length = "—" if f["length"] is None else f"{f['length']:.6g}"
            tree.insert("", "end", values=(f["severity"], f["armature"] or "—", f["bone"] or "—", length, f["fault"]), tags=(f["severity"],))
        ref_label = f" | Reference: {report['reference']}" if report.get("reference") else ""
        status.set(f"{report['source']} | {report['armature_count']} armatures | {report['bone_count']} bones | {len(report['flagged'])} flags{ref_label}")
        show_text(report["ai_status"] + ("\n\n" + report["ai_guidance"] if report.get("ai_guidance") else ""))
        save_report(report)
        ai_button.configure(state="normal" if report["flagged"] else "disabled")

    def show_data(data):
        nonlocal current_data
        current_data = data
        show_report(diagnose(data))
        reference_button.configure(state="disabled" if data["synthetic"] else "normal")

    def set_busy(value):
        nonlocal busy
        busy = value
        for button in (load_button, default_button, synthetic_button):
            button.configure(state="disabled" if value else "normal")
        ai_button.configure(state="normal" if not value and current and current["flagged"] else "disabled")
        reference_button.configure(state="normal" if not value and current_data and not current_data["synthetic"] else "disabled")

    def load(path=None):
        set_busy(True)
        status.set("Reading Blender armatures…")
        def worker():
            try:
                cmd = [sys.executable, str(HERE / "blender_worker.py")]
                if path:
                    cmd += ["--rig", path]
                subprocess.run(cmd, cwd=HERE, check=True, capture_output=True, timeout=90)
                data = json.loads((HERE / "bone_data.json").read_text(encoding="utf-8"))
                root.after(0, lambda: (show_data(data), set_busy(False)))
            except Exception as exc:
                msg = f"Rig import failed: {type(exc).__name__}"
                root.after(0, lambda: (status.set(msg), set_busy(False)))
        threading.Thread(target=worker, daemon=True).start()

    def browse():
        path = filedialog.askopenfilename(filetypes=[("Blender files", "*.blend")])
        if path:
            load(path)

    def compare_reference():
        if busy or current_data is None or current_data["synthetic"]:
            return
        path = filedialog.askopenfilename(title="Select known-good version of the same rig (same rest pose and placement)", filetypes=[("Blender files", "*.blend")])
        if not path:
            return
        data = current_data
        set_busy(True)
        status.set("Comparing rest positions against reference rig.")
        def worker():
            try:
                ref_path = HERE / "reference_data.json"
                subprocess.run([sys.executable, str(HERE / "blender_worker.py"), "--rig", path, "--output", str(ref_path)], cwd=HERE, check=True, capture_output=True, timeout=90)
                reference = json.loads(ref_path.read_text(encoding="utf-8"))
                report = diagnose(data, reference)
                root.after(0, lambda: (show_report(report), set_busy(False)))
            except Exception as exc:
                msg = f"Reference import failed: {type(exc).__name__}"
                root.after(0, lambda: (status.set(msg), set_busy(False)))
        threading.Thread(target=worker, daemon=True).start()

    def ask_ai():
        if busy or current is None:
            return
        if not messagebox.askyesno("Send diagnostic findings", "Send flagged armature/bone names and measurements to Nebius Token Factory? The Blender file and unflagged bones will not be sent."):
            return
        report = current.copy()
        set_busy(True)
        show_text("Waiting for Nebius guidance…")
        def worker():
            report.update(request_guidance(report))
            root.after(0, lambda: (show_report(report), set_busy(False)))
        threading.Thread(target=worker, daemon=True).start()

    default_button = ttk.Button(actions, text="Load Speed Demon", command=load)
    load_button = ttk.Button(actions, text="Open .blend", command=browse)
    synthetic_button = ttk.Button(actions, text="Synthetic fault test", command=lambda: show_data(synthetic_rig()))
    reference_button = ttk.Button(actions, text="Compare reference", command=compare_reference, state="disabled")
    ai_button = ttk.Button(actions, text="Ask Nebius", command=ask_ai, state="disabled")
    for button in (default_button, load_button, synthetic_button, reference_button, ai_button):
        button.pack(side="left", padx=(0, 8))
    root.after(100, load)
    root.mainloop()


if __name__ == "__main__":
    main()
