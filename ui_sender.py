# =============================================================
# ui_sender.py
# Sender GUI — run this on PC 1.
# Uses Tkinter (built into Python) to give a window for
# choosing a file and sending it securely.
# =============================================================

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading  # So the transfer doesn't freeze the window
import os
from datetime import datetime

from sender import send_file, DEFAULT_HOST, DEFAULT_PORT


# ---------------------------------------------------------------
# VALIDATION HELPERS (UI-level checks before calling sender.py)
# ---------------------------------------------------------------

def validate_ip_input(ip_str):
    """
    Basic check that the IP field looks like a valid IPv4 address.
    Format: 4 numbers separated by dots, each 0-255.
    e.g. "192.168.1.5" is valid, "192.168.1.x" or "" is not.
    """
    ip_str = ip_str.strip()
    if not ip_str:
        return False, "Receiver IP address cannot be empty."

    parts = ip_str.split(".")
    if len(parts) != 4:
        return False, "IP address must have 4 parts separated by dots (e.g. 192.168.1.5)."

    for part in parts:
        if not part.isdigit():
            return False, f"Each part of the IP must be a number. Got: '{part}'"
        if not (0 <= int(part) <= 255):
            return False, f"Each part of the IP must be 0–255. Got: '{part}'"

    return True, ip_str


def validate_port_input(port_str):
    """Checks the port field is a valid integer in range."""
    port_str = port_str.strip()
    if not port_str:
        return False, "Port cannot be empty."
    if not port_str.isdigit():
        return False, f"Port must be a number. Got: '{port_str}'"
    port = int(port_str)
    if not (1 <= port <= 65535):
        return False, f"Port must be between 1 and 65535. Got: {port}"
    return True, port


def validate_file_input(filepath):
    """Checks that a file was selected and that it actually exists."""
    if not filepath or not filepath.strip():
        return False, "No file selected. Please click 'Browse' to choose a file."
    if not os.path.isfile(filepath.strip()):
        return False, f"File no longer found on disk: {filepath}"
    if os.path.getsize(filepath.strip()) == 0:
        return False, "The selected file is empty and cannot be sent."
    return True, filepath.strip()


# ---------------------------------------------------------------
# MAIN SENDER GUI CLASS
# ---------------------------------------------------------------

class SenderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure File Transfer — Sender (PC 1)")
        self.root.geometry("750x750")
        self.root.resizable(True, True)
        self.root.minsize(700, 700)
        
        # Configure styles
        self._configure_styles()

        self.selected_file = tk.StringVar()
        self.ip_var         = tk.StringVar(value=DEFAULT_HOST)
        self.port_var       = tk.StringVar(value=str(DEFAULT_PORT))
        self.status_var     = tk.StringVar(value="Ready to send. Select a file and click Send.")

        self._build_ui()

    def _configure_styles(self):
        """Configure custom styles for better UI appearance."""
        style = ttk.Style()
        
        # Space Theme Colors
        self.bg_color = "#050505"      # Deep space black
        self.panel_bg = "#111111"      # Dark asteroid gray for cards
        self.text_main = "#E0E0E0"     # Starlight white
        self.text_muted = "#888888"    # Distant star gray
        self.primary_color = "#333333" # Button background (asteroid)
        self.primary_active = "#555555" # Button hover
        self.accent_color = "#FFFFFF"  # Bright star accent
        self.success_color = "#00FF66" # Neon green for success (sci-fi)
        self.error_color = "#FF3333"   # Neon red for error
        self.dark_bg = "#000000"       # Log background
        
        self.root.configure(bg=self.bg_color)
        
        # Configure ttk progressbar for dark theme
        style.theme_use('clam')
        style.configure("Horizontal.TProgressbar", 
                        background=self.text_main, 
                        troughcolor=self.bg_color, 
                        bordercolor=self.panel_bg, 
                        lightcolor=self.text_main, 
                        darkcolor=self.text_muted)

    def _animate_bg(self):
        """Animates the scrolling space background."""
        if not self.bg_img:
            return
        
        self.canvas.move(self.bg1, -self.bg_anim_speed, 0)
        self.canvas.move(self.bg2, -self.bg_anim_speed, 0)
        
        x1 = self.canvas.coords(self.bg1)[0]
        x2 = self.canvas.coords(self.bg2)[0]
        
        if x1 <= -self.bg_img_width:
            self.canvas.coords(self.bg1, x2 + self.bg_img_width, 0)
        if x2 <= -self.bg_img_width:
            self.canvas.coords(self.bg2, x1 + self.bg_img_width, 0)
            
        self.root.after(30, self._animate_bg)

    def _build_ui(self):
        """Builds all the UI widgets."""
        
        # Main container is now a Canvas for the animated background
        self.canvas = tk.Canvas(self.root, highlightthickness=0, bg=self.bg_color)
        self.canvas.pack(fill="both", expand=True)
        main_container = self.canvas
        
        # Load animated background
        self.bg_img = None
        self.bg_img_width = 0
        self.bg_anim_speed = 1
        try:
            import os
            from PIL import Image, ImageTk
            import pillow_avif
            bg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "space_bg.avif")
            img = Image.open(bg_path)
            
            # We want the image to fill the screen vertically
            screen_h = self.root.winfo_screenheight()
            if img.height < screen_h:
                ratio = screen_h / img.height
                new_w = int(img.width * ratio)
                img = img.resize((new_w, screen_h), Image.Resampling.LANCZOS)
                
            self.bg_img = ImageTk.PhotoImage(img)
            self.bg_img_width = self.bg_img.width()
            
            self.bg1 = self.canvas.create_image(0, 0, image=self.bg_img, anchor="nw")
            self.bg2 = self.canvas.create_image(self.bg_img_width, 0, image=self.bg_img, anchor="nw")
            
            self.root.after(30, self._animate_bg)
        except Exception as e:
            print(f"Animated background disabled: {e}")
        
        # --- Header with icon and title ---
        header_frame = tk.Frame(main_container, bg=self.bg_color)
        header_frame.pack(fill="x", pady=(10, 10), padx=20)
        
        # Title with better styling
        title_label = tk.Label(
            header_frame,
            text="✨ Secure File Sender",
            font=("Segoe UI", 20, "bold"),
            bg=self.bg_color,
            fg=self.text_main
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            header_frame,
            text="PC 1 → PC 2  |  AES-256 + RSA + SHA-256",
            font=("Segoe UI", 10),
            bg=self.bg_color,
            fg=self.text_muted
        )
        subtitle_label.pack(pady=(4, 0))
        
        # --- Connection Settings Card ---
        conn_card = tk.Frame(main_container, bg=self.panel_bg, relief="flat", bd=1)
        conn_card.pack(fill="x", pady=(0, 10), padx=20)
        
        # Card header
        conn_header = tk.Label(
            conn_card,
            text="🌐  Connection Settings",
            font=("Segoe UI", 12, "bold"),
            bg=self.panel_bg,
            fg=self.text_main,
            padx=15,
            pady=10,
            anchor="w"
        )
        conn_header.pack(fill="x")
        
        conn_content = tk.Frame(conn_card, bg=self.panel_bg, padx=15, pady=15)
        conn_content.pack(fill="x")
        
        # IP address row
        ip_frame = tk.Frame(conn_content, bg=self.panel_bg)
        ip_frame.pack(fill="x", pady=(0, 12))
        
        ip_label = tk.Label(
            ip_frame,
            text="📡 Receiver IP:",
            font=("Segoe UI", 10),
            bg=self.panel_bg,
            fg=self.text_main,
            width=15,
            anchor="w"
        )
        ip_label.pack(side="left")
        
        ip_entry = tk.Entry(
            ip_frame,
            textvariable=self.ip_var,
            width=20,
            font=("Segoe UI", 10),
            bg=self.dark_bg,
            fg=self.text_main,
            insertbackground=self.text_main,
            relief="solid",
            bd=1
        )
        ip_entry.pack(side="left", padx=(0, 10))
        
        ip_hint = tk.Label(
            ip_frame,
            text="e.g., 192.168.1.5",
            font=("Segoe UI", 8),
            bg=self.panel_bg,
            fg=self.text_muted
        )
        ip_hint.pack(side="left")
        
        # Port row
        port_frame = tk.Frame(conn_content, bg=self.panel_bg)
        port_frame.pack(fill="x")
        
        port_label = tk.Label(
            port_frame,
            text="🔌 Port:",
            font=("Segoe UI", 10),
            bg=self.panel_bg,
            fg=self.text_main,
            width=15,
            anchor="w"
        )
        port_label.pack(side="left")
        
        port_entry = tk.Entry(
            port_frame,
            textvariable=self.port_var,
            width=10,
            font=("Segoe UI", 10),
            bg=self.dark_bg,
            fg=self.text_main,
            insertbackground=self.text_main,
            relief="solid",
            bd=1
        )
        port_entry.pack(side="left", padx=(0, 10))
        
        port_hint = tk.Label(
            port_frame,
            text="Must match receiver's listening port",
            font=("Segoe UI", 8),
            bg=self.panel_bg,
            fg=self.text_muted
        )
        port_hint.pack(side="left")
        
        # --- File Selection Card ---
        file_card = tk.Frame(main_container, bg=self.panel_bg, relief="flat", bd=1)
        file_card.pack(fill="x", pady=(0, 10), padx=20)
        
        # Card header
        file_header = tk.Label(
            file_card,
            text="📁  File Selection",
            font=("Segoe UI", 12, "bold"),
            bg=self.panel_bg,
            fg=self.text_main,
            padx=15,
            pady=10,
            anchor="w"
        )
        file_header.pack(fill="x")
        
        file_content = tk.Frame(file_card, bg=self.panel_bg, padx=15, pady=15)
        file_content.pack(fill="x")
        
        # File selection row
        file_select_frame = tk.Frame(file_content, bg=self.panel_bg)
        file_select_frame.pack(fill="x", pady=(0, 10))
        
        file_entry = tk.Entry(
            file_select_frame,
            textvariable=self.selected_file,
            width=50,
            font=("Segoe UI", 10),
            state="readonly",
            relief="solid",
            bd=1,
            readonlybackground=self.dark_bg,
            fg=self.text_main
        )
        file_entry.pack(side="left", padx=(0, 10))
        
        browse_btn = tk.Button(
            file_select_frame,
            text="📂 Browse...",
            font=("Segoe UI", 10),
            bg=self.primary_color,
            fg=self.text_main,
            activebackground=self.primary_active,
            activeforeground=self.text_main,
            cursor="hand2",
            relief="flat",
            padx=15,
            pady=5,
            command=self._browse_file
        )
        browse_btn.pack(side="left")
        
        # File info label (shows size after selection)
        self.file_info_label = tk.Label(
            file_content,
            text="",
            font=("Segoe UI", 9),
            bg=self.panel_bg,
            fg=self.text_muted,
            anchor="w"
        )
        self.file_info_label.pack(fill="x")
        
        # --- Security Info Card ---
        security_card = tk.Frame(main_container, bg="#0D1B0E", relief="flat", bd=1)
        security_card.pack(fill="x", pady=(0, 10), padx=20)
        
        security_content = tk.Frame(security_card, bg="#0D1B0E", padx=15, pady=12)
        security_content.pack(fill="x")
        
        security_icon = tk.Label(security_content, text="🔒", font=("Segoe UI", 14), bg="#0D1B0E", fg=self.success_color)
        security_icon.pack(side="left", padx=(0, 10))
        
        security_text_frame = tk.Frame(security_content, bg="#0D1B0E")
        security_text_frame.pack(side="left", fill="x", expand=True)
        
        tk.Label(
            security_text_frame,
            text="End-to-End Encrypted Transfer",
            font=("Segoe UI", 10, "bold"),
            bg="#0D1B0E",
            fg=self.success_color,
            anchor="w"
        ).pack(anchor="w")
        
        tk.Label(
            security_text_frame,
            text="AES-256 + RSA-2048 encryption with SHA-256 integrity verification",
            font=("Segoe UI", 9),
            bg="#0D1B0E",
            fg=self.text_main,
            anchor="w"
        ).pack(anchor="w")
        
        # --- Send Button ---
        self.send_btn = tk.Button(
            main_container,
            text="🚀  Send File Securely",
            font=("Segoe UI", 12, "bold"),
            bg=self.primary_color,
            fg=self.text_main,
            activebackground=self.primary_active,
            activeforeground=self.text_main,
            cursor="hand2",
            relief="flat",
            padx=30,
            pady=12,
            command=self._start_send
        )
        self.send_btn.pack(pady=(0, 10), padx=20)
        
        # --- Status Bar ---
        status_frame = tk.Frame(main_container, bg=self.panel_bg, relief="flat", bd=1)
        status_frame.pack(fill="x", pady=(0, 10), padx=20)
        
        status_text_frame = tk.Frame(status_frame, bg=self.panel_bg)
        status_text_frame.pack(fill="x")
        
        status_icon = tk.Label(status_text_frame, text="📊", font=("Segoe UI", 10), bg=self.panel_bg, fg=self.text_muted)
        status_icon.pack(side="left", padx=(10, 5), pady=8)
        
        status_label = tk.Label(
            status_text_frame,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            bg=self.panel_bg,
            fg=self.text_main,
            anchor="w"
        )
        status_label.pack(side="left", fill="x", expand=True, padx=5, pady=8)
        
        # Progress bar
        self.progress = ttk.Progressbar(status_frame, orient="horizontal", mode="indeterminate")
        self.progress.pack(fill="x", padx=10, pady=(0, 10))
        
        # --- Log Window with better styling ---
        log_frame = tk.LabelFrame(
            main_container,
            text="📋 Transfer Log",
            font=("Segoe UI", 10, "bold"),
            bg=self.bg_color,
            fg=self.text_main,
            padx=8,
            pady=8,
            bd=1,
            relief="solid"
        )
        log_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        
        # Custom scrollbar
        log_text_frame = tk.Frame(log_frame, bg=self.dark_bg)
        log_text_frame.pack(fill="both", expand=True)
        
        self.log_box = scrolledtext.ScrolledText(
            log_text_frame,
            height=6,
            state="disabled",
            font=("Consolas", 9),
            bg=self.dark_bg,
            fg=self.text_muted,
            insertbackground=self.text_main,
            relief="flat",
            bd=0,
            wrap=tk.WORD
        )
        self.log_box.pack(fill="both", expand=True)


    def _browse_file(self):
        """Opens a file dialog so the user can pick a file to send."""
        filepath = filedialog.askopenfilename(
            title="Select a file to send",
            filetypes=[("All Files", "*.*")]
        )
        if filepath:
            self.selected_file.set(filepath)
            size_bytes = os.path.getsize(filepath)
            size_str = self._human_size(size_bytes)
            
            # Display file info with icon
            file_icon = "📄"
            self.file_info_label.config(
                text=f"{file_icon}  {os.path.basename(filepath)}  |  💾 {size_str}",
                fg="#2E7D32"
            )
            self._log(f"📂 Selected file: {os.path.basename(filepath)} ({size_str})")

    def _human_size(self, num_bytes):
        """Converts bytes to a human-readable string like '2.3 MB'."""
        for unit in ["B", "KB", "MB", "GB"]:
            if num_bytes < 1024:
                return f"{num_bytes:.1f} {unit}"
            num_bytes /= 1024
        return f"{num_bytes:.1f} TB"

    def _log(self, message):
        """Appends a message to the log window with timestamp and color tags."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}\n"
        
        self.log_box.config(state="normal")
        
        # Configure tags
        self.log_box.tag_configure("success", foreground=self.success_color)
        self.log_box.tag_configure("error", foreground=self.error_color)
        self.log_box.tag_configure("info", foreground="#FFD700")
        
        # Determine tag
        tag = None
        if "[SUCCESS]" in message or "SUCCESS!" in message:
            tag = "success"
        elif "[ERROR]" in message or "ERROR:" in message:
            tag = "error"
        elif "[INFO]" in message:
            tag = "info"
            
        if tag:
            self.log_box.insert(tk.END, formatted_msg, tag)
        else:
            self.log_box.insert(tk.END, formatted_msg)
            
        self.log_box.see(tk.END)
        self.log_box.config(state="disabled")

    def _set_status(self, message):
        """Updates the status bar."""
        self.status_var.set(message)

    def _start_send(self):
        """
        Validates all inputs first, then starts the file transfer
        in a background thread so the GUI doesn't freeze.
        """
        # Validate IP
        ok, result = validate_ip_input(self.ip_var.get())
        if not ok:
            messagebox.showerror("Invalid IP Address", result)
            return

        # Validate port
        ok, result = validate_port_input(self.port_var.get())
        if not ok:
            messagebox.showerror("Invalid Port", result)
            return

        # Validate file selection
        ok, filepath = validate_file_input(self.selected_file.get())
        if not ok:
            messagebox.showerror("No File Selected", filepath)
            return

        # Get host and port
        host = self.ip_var.get().strip()
        port = int(self.port_var.get().strip())

        # Disable button during transfer with visual feedback
        self.send_btn.config(
            state="disabled",
            text="⏳  Sending... Please wait",
            bg="#95a5a6",
            cursor="watch"
        )
        self._set_status("🔄 Connecting to receiver and sending file...")
        self._log("─" * 60)
        self._log(f"🎯 Target: {host}:{port}")
        self._log(f"📤 Starting transfer of: {os.path.basename(filepath)}")

        # Start indeterminate progress
        self.progress.config(mode="indeterminate")
        self.progress.start(15)

        # Run in a background thread
        thread = threading.Thread(
            target=self._do_send,
            args=(filepath, host, port),
            daemon=True
        )
        thread.start()

    def _do_send(self, filepath, host, port):
        """Runs the actual send in a thread. Updates UI when done."""
        def status_cb(msg):
            self.root.after(0, lambda m=msg: self._log(m))
            if "[INFO] Sending encrypted file data" in msg:
                self.root.after(0, lambda: self.progress.stop())
                self.root.after(0, lambda: self.progress.config(mode="determinate", value=0, maximum=100))
                
        def progress_cb(current, total):
            if total > 0:
                percent = (current / total) * 100
                self.root.after(0, lambda p=percent: self.progress.config(value=p))

        try:
            success, result = send_file(
                filepath, 
                host=host, 
                port=port, 
                status_callback=status_cb,
                progress_callback=progress_cb
            )

            # Schedule UI update on main thread
            if success:
                self.root.after(0, lambda: self._on_success(result))
            else:
                self.root.after(0, lambda: self._on_failure(result))
        except Exception as e:
            self.root.after(0, lambda err=str(e): self._on_failure(err))

    def _on_success(self, file_hash):
        """Called when file is successfully sent and verified."""
        self._log(f"✅ SUCCESS! File sent and verified.")
        self._log(f"🔐 SHA-256: {file_hash}")
        self._set_status("✅ Transfer complete! File verified on receiver side")
        
        self.progress.stop()
        self.progress.config(value=100)
        
        # Reset button with success indication
        self.send_btn.config(
            state="normal",
            text="🚀  Send File Securely",
            bg=self.primary_color,
            cursor="hand2"
        )
        
        messagebox.showinfo(
            "Transfer Complete",
            f"✅ File sent successfully!\n\n"
            f"🔐 SHA-256 Hash:\n{file_hash}\n\n"
            f"The receiver has verified the file integrity."
        )

    def _on_failure(self, error_msg):
        """Called when something goes wrong."""
        self._log(f"❌ ERROR: {error_msg}")
        self._set_status("❌ Transfer failed. Check log for details")
        
        self.progress.stop()
        self.progress.config(value=0)
        
        # Reset button with error indication
        self.send_btn.config(
            state="normal",
            text="🚀  Send File Securely",
            bg=self.primary_color,
            cursor="hand2"
        )
        
        messagebox.showerror("Transfer Failed", str(error_msg))


# ---------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    
    # Set application icon if available
    try:
        root.iconbitmap(default='icon.ico')
    except:
        pass
    
    app = SenderApp(root)
    root.mainloop()