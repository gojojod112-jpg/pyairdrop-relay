import socket
import threading
import struct
import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

RELAY_HOST = '127.0.0.1'
RELAY_PORT = 5000
LOCAL_PORT = 5001
DISCOVERY_PORT = 5002
CHUNK_SIZE = 65536

# Modern Dark Palette
BG_DARK = "#0B1120"
CARD_BG = "#1E293B"
TAB_INACTIVE = "#162032"
ACCENT_BLUE = "#3B82F6"
ACCENT_GREEN = "#10B981"
TEXT_WHITE = "#F8FAFC"
TEXT_GRAY = "#94A3B8"

class PyAirDropResponsive:
    def __init__(self, root):
        self.root = root
        self.root.title("PyAirDrop")
        self.root.configure(bg=BG_DARK)

        # Screen size detect karo (Phone vs Laptop)
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.is_mobile = sw < 750

        if not self.is_mobile:
            try:
                self.root.state('zoomed')
            except Exception:
                self.root.geometry(f"{sw}x{sh}")
        else:
            self.root.geometry(f"{sw}x{sh}")

        # Responsive Font Sizes
        self.f_splash = ("Segoe UI", 26 if self.is_mobile else 42, "bold")
        self.f_header = ("Segoe UI", 14 if self.is_mobile else 20, "bold")
        self.f_title = ("Segoe UI", 12 if self.is_mobile else 16, "bold")
        self.f_body = ("Segoe UI", 10 if self.is_mobile else 12)
        self.f_small = ("Segoe UI", 8 if self.is_mobile else 10)
        self.f_btn = ("Segoe UI", 11 if self.is_mobile else 13, "bold")

        self.device_name = socket.gethostname()
        self.discovered_devices = {}
        self.is_receiving_local = False
        self.active_tab = "local"

        self.show_splash()

    # ================= 1. SPLASH SCREEN =================
    def show_splash(self):
        self.splash = tk.Frame(self.root, bg=BG_DARK)
        self.splash.place(relx=0, rely=0, relwidth=1, relheight=1)

        box = tk.Frame(self.splash, bg=BG_DARK)
        box.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(box, text="⚡", font=("Segoe UI", 48 if self.is_mobile else 64), bg=BG_DARK, fg=ACCENT_BLUE).pack()
        tk.Label(box, text="PyAirDrop", font=self.f_splash, bg=BG_DARK, fg=TEXT_WHITE).pack(pady=5)
        tk.Label(box, text="Wireless File Transfer", font=self.f_body, bg=BG_DARK, fg=TEXT_GRAY).pack()

        self.root.after(1800, self.build_main_ui)

    # ================= 2. MAIN UI (MOBILE + DESKTOP READY) =================
    def build_main_ui(self):
        self.splash.destroy()
        pad_x = 15 if self.is_mobile else 60

        # Top Bar
        header = tk.Frame(self.root, bg=CARD_BG, pady=12, padx=pad_x)
        header.pack(fill="x")
        tk.Label(header, text="⚡ PyAirDrop", font=self.f_header, bg=CARD_BG, fg=TEXT_WHITE).pack(side="left")
        tk.Label(header, text=f"● {self.device_name[:12]}", font=self.f_small, bg=CARD_BG, fg=ACCENT_GREEN).pack(side="right")

        # Mode Switcher Tabs
        tab_bar = tk.Frame(self.root, bg=BG_DARK, pady=12, padx=pad_x)
        tab_bar.pack(fill="x")

        self.tab_local_btn = tk.Button(tab_bar, text="📡 Nearby Wi-Fi", font=self.f_btn, relief="flat", pady=10,
                                       command=lambda: self.switch_tab("local"))
        self.tab_local_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))

        self.tab_cloud_btn = tk.Button(tab_bar, text="🌍 Long Distance", font=self.f_btn, relief="flat", pady=10,
                                       command=lambda: self.switch_tab("cloud"))
        self.tab_cloud_btn.pack(side="right", expand=True, fill="x", padx=(5, 0))

        # Main Content Area
        self.content_area = tk.Frame(self.root, bg=BG_DARK, padx=pad_x)
        self.content_area.pack(expand=True, fill="both")

        # --- TAB 1: NEARBY WI-FI FRAME ---
        self.local_frame = tk.Frame(self.content_area, bg=CARD_BG, padx=18, pady=18)
        
        tk.Label(self.local_frame, text="Available Devices Nearby", font=self.f_title, bg=CARD_BG, fg=TEXT_WHITE).pack(anchor="w")
        tk.Label(self.local_frame, text="Select a device below to send, or tap Receive to appear on other devices.",
                 font=self.f_small, bg=CARD_BG, fg=TEXT_GRAY, wraplength=320 if self.is_mobile else 600, justify="left").pack(anchor="w", pady=(2, 10))

        self.device_listbox = tk.Listbox(self.local_frame, bg="#0F172A", fg=TEXT_WHITE, font=self.f_body,
                                         selectbackground=ACCENT_BLUE, borderwidth=0, highlightthickness=1,
                                         highlightcolor=ACCENT_BLUE, height=6)
        self.device_listbox.pack(fill="both", expand=True, pady=(0, 15))

        # Clean Stacked Action Buttons
        tk.Button(self.local_frame, text="📤  SEND FILE TO SELECTED", bg=ACCENT_BLUE, fg=TEXT_WHITE,
                  font=self.f_btn, relief="flat", pady=12, cursor="hand2", command=self.send_local).pack(fill="x", pady=(0, 10))

        self.recv_local_btn = tk.Button(self.local_frame, text="📥  RECEIVE FILE (MAKE VISIBLE)", bg=ACCENT_GREEN, fg=TEXT_WHITE,
                                        font=self.f_btn, relief="flat", pady=12, cursor="hand2", command=self.start_receive_local)
        self.recv_local_btn.pack(fill="x")

        # --- TAB 2: LONG DISTANCE FRAME ---
        self.cloud_frame = tk.Frame(self.content_area, bg=CARD_BG, padx=18, pady=18)

        tk.Label(self.cloud_frame, text="Internet Transfer via Room Code", font=self.f_title, bg=CARD_BG, fg=TEXT_WHITE).pack(anchor="w")
        tk.Label(self.cloud_frame, text="Enter receiver's 4-digit code to send, or generate your own code to receive.",
                 font=self.f_small, bg=CARD_BG, fg=TEXT_GRAY, wraplength=320 if self.is_mobile else 600, justify="left").pack(anchor="w", pady=(2, 15))

        tk.Label(self.cloud_frame, text="4-Digit Room Code:", font=self.f_body, bg=CARD_BG, fg=TEXT_WHITE).pack(anchor="w")
        self.room_entry = tk.Entry(self.cloud_frame, font=("Segoe UI", 18, "bold"), bg="#0F172A", fg=TEXT_WHITE,
                                   insertbackground=TEXT_WHITE, relief="flat", justify="center")
        self.room_entry.pack(fill="x", ipady=10, pady=(6, 18))

        tk.Button(self.cloud_frame, text="📤  SEND FILE WITH CODE", bg=ACCENT_BLUE, fg=TEXT_WHITE,
                  font=self.f_btn, relief="flat", pady=12, cursor="hand2", command=self.send_cloud).pack(fill="x", pady=(0, 10))

        tk.Button(self.cloud_frame, text="📥  RECEIVE & GET CODE", bg=ACCENT_GREEN, fg=TEXT_WHITE,
                  font=self.f_btn, relief="flat", pady=12, cursor="hand2", command=self.receive_cloud).pack(fill="x")

        # Bottom Status Bar
        footer = tk.Frame(self.root, bg=CARD_BG, padx=pad_x, pady=14)
        footer.pack(fill="x", side="bottom")

        self.status_var = tk.StringVar(value="Ready • Scanning for nearby devices...")
        tk.Label(footer, textvariable=self.status_var, font=self.f_small, bg=CARD_BG, fg=TEXT_WHITE,
                 wraplength=340 if self.is_mobile else 800, justify="left").pack(anchor="w")

        self.progress = ttk.Progressbar(footer, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", pady=(8, 0))

        self.switch_tab("local")
        threading.Thread(target=self.listen_for_devices, daemon=True).start()

    def switch_tab(self, tab_name):
        self.active_tab = tab_name
        if tab_name == "local":
            self.tab_local_btn.config(bg=ACCENT_BLUE, fg=TEXT_WHITE)
            self.tab_cloud_btn.config(bg=TAB_INACTIVE, fg=TEXT_GRAY)
            self.cloud_frame.pack_forget()
            self.local_frame.pack(expand=True, fill="both", pady=(0, 15))
        else:
            self.tab_cloud_btn.config(bg=ACCENT_BLUE, fg=TEXT_WHITE)
            self.tab_local_btn.config(bg=TAB_INACTIVE, fg=TEXT_GRAY)
            self.local_frame.pack_forget()
            self.cloud_frame.pack(expand=True, fill="both", pady=(0, 15))

    # ================= AUTO-DISCOVERY =================
    def broadcast_presence(self):
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        msg = f"PYAIRDROP_HERE:{self.device_name}".encode('utf-8')
        while self.is_receiving_local:
            try:
                udp.sendto(msg, ('<broadcast>', DISCOVERY_PORT))
            except Exception:
                pass
            time.sleep(1.5)
        udp.close()

    def listen_for_devices(self):
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            udp.bind(('', DISCOVERY_PORT))
        except Exception:
            return

        while True:
            try:
                data, addr = udp.recvfrom(1024)
                text = data.decode('utf-8')
                if text.startswith("PYAIRDROP_HERE:"):
                    dev_name = text.split(":", 1)[1]
                    ip = addr[0]
                    display_text = f"📱 {dev_name} ({ip})"
                    if display_text not in self.discovered_devices:
                        self.discovered_devices[display_text] = ip
                        self.root.after(0, lambda d=display_text: self.device_listbox.insert(tk.END, d))
            except Exception:
                pass

    # ================= ACTIONS =================
    def start_receive_local(self):
        save_dir = filedialog.askdirectory(title="Select Save Folder")
        if not save_dir:
            return
        self.is_receiving_local = True
        self.recv_local_btn.config(state="disabled", text="📡 WAITING FOR SENDER...")
        threading.Thread(target=self.broadcast_presence, daemon=True).start()
        threading.Thread(target=self.receive_worker, args=("local", save_dir), daemon=True).start()

    def send_local(self):
        selection = self.device_listbox.curselection()
        if not selection:
            messagebox.showwarning("Select Device", "Tap a device from the list first!")
            return
        target_ip = self.discovered_devices[self.device_listbox.get(selection[0])]
        filepath = filedialog.askopenfilename(title="Select File to Send")
        if not filepath:
            return
        threading.Thread(target=self.send_worker, args=("local", filepath, target_ip), daemon=True).start()

    def send_cloud(self):
        code = self.room_entry.get().strip()
        if len(code) != 4 or not code.isdigit():
            messagebox.showwarning("Invalid Code", "Enter a 4-digit Room Code!")
            return
        filepath = filedialog.askopenfilename(title="Select File to Send")
        if not filepath:
            return
        threading.Thread(target=self.send_worker, args=("cloud", filepath, code), daemon=True).start()

    def receive_cloud(self):
        save_dir = filedialog.askdirectory(title="Select Save Folder")
        if not save_dir:
            return
        threading.Thread(target=self.receive_worker, args=("cloud", save_dir), daemon=True).start()

    # ================= TRANSFER WORKERS =================
    def send_worker(self, mode, filepath, target):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if mode == "local":
                self.status_var.set(f"Connecting to {target}...")
                sock.connect((target, LOCAL_PORT))
            else:
                self.status_var.set("Connecting to Relay Server...")
                sock.connect((RELAY_HOST, RELAY_PORT))
                sock.sendall(b'S')
                sock.sendall(target.encode('utf-8'))
                if sock.recv(2) != b"OK":
                    raise ConnectionError("Invalid Room Code or Receiver offline!")

            filename = os.path.basename(filepath).encode('utf-8')
            filesize = os.path.getsize(filepath)
            sock.sendall(struct.pack('!IQ', len(filename), filesize) + filename)

            sent = 0
            with open(filepath, 'rb') as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    sock.sendall(chunk)
                    sent += len(chunk)
                    percent = (sent / filesize) * 100
                    self.progress["value"] = percent
                    self.status_var.set(f"Sending: {percent:.1f}% ({sent // (1024*1024)} MB / {filesize // (1024*1024)} MB)")

            self.status_var.set("✅ File Sent Successfully!")
            messagebox.showinfo("Done", "File transfer complete!")
        except Exception as e:
            self.status_var.set(f"❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            sock.close()

    def recv_exact(self, sock, num_bytes):
        data = bytearray()
        while len(data) < num_bytes:
            packet = sock.recv(num_bytes - len(data))
            if not packet:
                raise ConnectionError("Connection lost!")
            data.extend(packet)
        return bytes(data)

    def receive_worker(self, mode, save_dir):
        conn = None
        server_sock = None
        try:
            if mode == "local":
                server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server_sock.bind(('0.0.0.0', LOCAL_PORT))
                server_sock.listen(1)
                self.status_var.set(f"📡 Visible as '{self.device_name}'. Waiting...")
                conn, addr = server_sock.accept()
                self.is_receiving_local = False
            else:
                self.status_var.set("Generating Room Code...")
                conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                conn.connect((RELAY_HOST, RELAY_PORT))
                conn.sendall(b'R')
                room_code = conn.recv(4).decode('utf-8')
                self.status_var.set(f"🔑 Share this Room Code: {room_code}")
                if conn.recv(2) != b"OK":
                    raise ConnectionError("Handshake failed!")

            raw_header = self.recv_exact(conn, 12)
            name_len, filesize = struct.unpack('!IQ', raw_header)
            filename = self.recv_exact(conn, name_len).decode('utf-8')

            save_path = os.path.join(save_dir, filename)
            received = 0
            with open(save_path, 'wb') as f:
                while received < filesize:
                    chunk = conn.recv(min(CHUNK_SIZE, filesize - received))
                    if not chunk:
                        break
                    f.write(chunk)
                    received += len(chunk)
                    percent = (received / filesize) * 100
                    self.progress["value"] = percent
                    self.status_var.set(f"Receiving {filename}: {percent:.1f}%")

            self.status_var.set(f"✅ Saved: {filename}")
            messagebox.showinfo("Done", f"Saved to:\n{save_path}")
        except Exception as e:
            self.status_var.set(f"❌ Error: {e}")
            messagebox.showerror("Error", str(e))
        finally:
            self.is_receiving_local = False
            self.recv_local_btn.config(state="normal", text="📥  RECEIVE FILE (MAKE VISIBLE)")
            if conn: conn.close()
            if server_sock: server_sock.close()

if __name__ == "__main__":
    root = tk.Tk()
    app = PyAirDropResponsive(root)
    root.mainloop()