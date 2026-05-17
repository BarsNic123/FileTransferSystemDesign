# =============================================================
# ui_receiver.py
# Receiver GUI — run this on PC 2.
# Lets the user start listening and shows progress + results.
# =============================================================

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import threading
import socket
import os
from datetime import datetime

from receiver import receive_file, LISTEN_PORT, SAVE_DIR


# ---------------------------------------------------------------
# VALIDATION HELPERS
# ---------------------------------------------------------------

def validate_port_input(port_str):
    """Checks the port field is a valid number in range 1–65535."""
    port_str = port_str.strip()
    if not port_str:
        return False, "Port cannot be empty."
    if not port_str.isdigit():
        return False, f"Port must be a number. Got: '{port_str}'"
    port = int(port_str)
    if not (1 <= port <= 65535):
        return False, f"Port must be between 1 and 65535. Got: {port}"
    return True, port


def validate_save_dir_input(path_str):
    """
    Checks the save directory path is not empty.
    The actual directory creation is handled by receiver.py.
    """
    if not path_str or not path_str.strip():
        return False, "Save folder path cannot be empty."
    return True, path_str.strip()


# ---------------------------------------------------------------
# MAIN RECEIVER GUI CLASS
# ---------------------------------------------------------------

class ReceiverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure File Transfer — Receiver (PC 2)")
        self.root.geometry("750x750")
        self.root.resizable(True, True)
        self.root.minsize(700, 700)
        
        # Configure styles
        self._configure_styles()
        
        self.port_var    = tk.StringVar(value=str(LISTEN_PORT))
        self.savedir_var = tk.StringVar(value=SAVE_DIR)
        self.status_var  = tk.StringVar(value="Idle. Click 'Start Receiving' to wait for a file.")
        self.stop_event  = threading.Event()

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
        
        # Custom button style
        style.configure("Accent.TButton", 
                       font=("Segoe UI", 11, "bold"),
                       padding=(20, 10))
        
        style.configure("Success.TLabel", 
                       foreground=self.success_color,
                       font=("Segoe UI", 10))
        
        style.configure("Error.TLabel", 
                       foreground=self.error_color,
                       font=("Segoe UI", 10, "bold"))
                       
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
            text="✨ Secure File Receiver",
            font=("Segoe UI", 20, "bold"),
            bg=self.bg_color,
            fg=self.text_main
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            header_frame,
            text="PC 2  |  AES-256 + RSA + SHA-256 Verification",
            font=("Segoe UI", 10),
            bg=self.bg_color,
            fg=self.text_muted
        )
        subtitle_label.pack(pady=(2, 0))
        
        # --- Settings Card ---
        settings_card = tk.Frame(main_container, bg=self.panel_bg, relief="flat", bd=1)
        settings_card.pack(fill="x", pady=(0, 10), padx=20)
        
        # Card header
        settings_header = tk.Label(
            settings_card,
            text="⚙️  Configuration Settings",
            font=("Segoe UI", 12, "bold"),
            bg=self.panel_bg,
            fg=self.text_main,
            padx=15,
            pady=10,
            anchor="w"
        )
        settings_header.pack(fill="x")
        
        settings_content = tk.Frame(settings_card, bg=self.panel_bg, padx=15, pady=15)
        settings_content.pack(fill="x")
        
        # Port row with better layout
        port_frame = tk.Frame(settings_content, bg=self.panel_bg)
        port_frame.pack(fill="x", pady=(0, 12))
        
        port_label = tk.Label(
            port_frame, 
            text="📡 Listen Port:",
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
            text="Must match sender's port",
            font=("Segoe UI", 8),
            bg=self.panel_bg,
            fg=self.text_muted
        )
        port_hint.pack(side="left")
        
        # Save directory row
        dir_frame = tk.Frame(settings_content, bg=self.panel_bg)
        dir_frame.pack(fill="x")
        
        dir_label = tk.Label(
            dir_frame, 
            text="💾 Save Folder:",
            font=("Segoe UI", 10),
            bg=self.panel_bg,
            fg=self.text_main,
            width=15,
            anchor="w"
        )
        dir_label.pack(side="left")
        
        dir_entry = tk.Entry(
            dir_frame, 
            textvariable=self.savedir_var, 
            width=30,
            font=("Segoe UI", 10),
            bg=self.dark_bg,
            fg=self.text_main,
            insertbackground=self.text_main,
            relief="solid",
            bd=1
        )
        dir_entry.pack(side="left", padx=(0, 5))
        
        browse_btn = tk.Button(
            dir_frame,
            text="📂 Browse...",
            font=("Segoe UI", 9),
            bg=self.primary_color,
            fg=self.text_main,
            activebackground=self.primary_active,
            activeforeground=self.text_main,
            cursor="hand2",
            relief="flat",
            padx=10,
            command=self._browse_folder
        )
        browse_btn.pack(side="left", padx=(0, 10))
        
        dir_hint = tk.Label(
            dir_frame,
            text="Auto-created if missing",
            font=("Segoe UI", 8),
            bg=self.panel_bg,
            fg=self.text_muted
        )
        dir_hint.pack(side="left")
        
        # --- IP Info Card ---
        ip_card = tk.Frame(main_container, bg="#0D111A", relief="flat", bd=1)
        ip_card.pack(fill="x", pady=(0, 10), padx=20)
        
        ip_content = tk.Frame(ip_card, bg="#0D111A", padx=15, pady=12)
        ip_content.pack(fill="x")
        
        ip_icon = tk.Label(ip_content, text="ℹ️", font=("Segoe UI", 14), bg="#0D111A", fg=self.accent_color)
        ip_icon.pack(side="left", padx=(0, 10))
        
        ip_text_frame = tk.Frame(ip_content, bg="#0D111A")
        ip_text_frame.pack(side="left", fill="x", expand=True)
        
        # Get local IP safely
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except:
            local_ip = socket.gethostbyname(socket.gethostname())
        
        tk.Label(
            ip_text_frame,
            text=f"Your Local IP Address: {local_ip}",
            font=("Segoe UI", 10, "bold"),
            bg="#0D111A",
            fg=self.accent_color,
            anchor="w"
        ).pack(anchor="w")
        
        tk.Label(
            ip_text_frame,
            text="Run: ipconfig (Windows)  |  hostname -I (Linux/Mac)",
            font=("Segoe UI", 9),
            bg="#0D111A",
            fg=self.text_muted,
            anchor="w"
        ).pack(anchor="w")
        
        # --- Listen Buttons Frame ---
        btn_frame = tk.Frame(main_container, bg=self.bg_color)
        btn_frame.pack(pady=(0, 10), padx=20)
        
        self.listen_btn = tk.Button(
            btn_frame,
            text="🎧  Start Receiving",
            font=("Segoe UI", 12, "bold"),
            bg=self.primary_color,
            fg=self.text_main,
            activebackground=self.primary_active,
            activeforeground=self.text_main,
            cursor="hand2",
            relief="flat",
            padx=20,
            pady=12,
            command=self._start_listening
        )
        self.listen_btn.pack(side="left", padx=5)

        self.stop_btn = tk.Button(
            btn_frame,
            text="⏹️ Stop Receiving",
            font=("Segoe UI", 12, "bold"),
            bg=self.error_color,
            fg=self.text_main,
            activebackground="#CC0000",
            activeforeground=self.text_main,
            cursor="hand2",
            relief="flat",
            padx=20,
            pady=12,
            command=self._stop_listening,
            state="disabled"
        )
        self.stop_btn.pack(side="left", padx=5)
        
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
        
        # --- Result Card (hidden until a file is received) ---
        self.result_card = tk.Frame(main_container, bg=self.panel_bg, relief="flat", bd=1)
        
        result_header = tk.Label(
            self.result_card,
            text="✅  Last Received File",
            font=("Segoe UI", 11, "bold"),
            bg=self.panel_bg,
            fg=self.success_color,
            padx=15,
            pady=10,
            anchor="w"
        )
        result_header.pack(fill="x")
        
        result_content = tk.Frame(self.result_card, bg=self.panel_bg, padx=15, pady=15)
        result_content.pack(fill="x")
        
        # File info with icon
        file_info_frame = tk.Frame(result_content, bg=self.panel_bg)
        file_info_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(file_info_frame, text="📄", font=("Segoe UI", 12), bg=self.panel_bg).pack(side="left", padx=(0, 8))
        self.result_file_label = tk.Label(file_info_frame, text="—", font=("Segoe UI", 10, "bold"), bg=self.panel_bg, fg=self.success_color)
        self.result_file_label.pack(side="left")
        
        # Hash info
        hash_frame = tk.Frame(result_content, bg=self.panel_bg)
        hash_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(hash_frame, text="🔑", font=("Segoe UI", 10), bg=self.panel_bg).pack(side="left", padx=(0, 8))
        self.result_hash_label = tk.Label(
            hash_frame,
            text="SHA-256: —",
            font=("Consolas", 9),
            bg=self.panel_bg,
            fg=self.text_muted
        )
        self.result_hash_label.pack(side="left")
        
        # Status
        status_info_frame = tk.Frame(result_content, bg=self.panel_bg)
        status_info_frame.pack(fill="x")
        
        tk.Label(status_info_frame, text="⚡", font=("Segoe UI", 10), bg=self.panel_bg).pack(side="left", padx=(0, 8))
        self.result_status_label = tk.Label(
            status_info_frame,
            text="",
            font=("Segoe UI", 9),
            bg=self.panel_bg
        )
        self.result_status_label.pack(side="left")
        
        # --- Log Window with better styling ---
        self.log_frame = tk.LabelFrame(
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
        self.log_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        
        # Custom scrollbar
        log_text_frame = tk.Frame(self.log_frame, bg=self.dark_bg)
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
        
        # Initially hide result card
        self.result_card.pack_forget()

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
        """Updates the status bar text."""
        self.status_var.set(message)
        
    def _browse_folder(self):
        """Opens a folder selection dialog."""
        folder = filedialog.askdirectory(title="Select Save Folder")
        if folder:
            self.savedir_var.set(folder)

    def _stop_listening(self):
        """Signals the receive thread to stop."""
        self.stop_event.set()
        self.stop_btn.config(state="disabled")
        self._set_status("Stopping receiver...")

    def _start_listening(self):
        """
        Validates settings, then starts waiting for a connection
        in a background thread.
        """
        # Validate port
        ok, result = validate_port_input(self.port_var.get())
        if not ok:
            messagebox.showerror("Invalid Port", result)
            return

        # Validate save directory input
        ok, save_dir = validate_save_dir_input(self.savedir_var.get())
        if not ok:
            messagebox.showerror("Invalid Save Folder", save_dir)
            return

        # Update receiver.py's settings dynamically from the UI
        import receiver as receiver_module
        receiver_module.LISTEN_PORT = int(self.port_var.get().strip())
        receiver_module.SAVE_DIR    = save_dir

        # Disable listen button, enable stop button
        self.listen_btn.config(
            state="disabled",
            text="⏳  Waiting for sender...",
            bg="#95a5a6",
            cursor="watch"
        )
        self.stop_btn.config(state="normal")
        
        self.stop_event.clear()
        
        self._set_status(f"Waiting for incoming connection on port {self.port_var.get()}...")
        self._log("─" * 60)
        self._log(f"🎧 Ready to receive on port {self.port_var.get()}")
        self._log(f"💾 Files will be saved to: {save_dir}")
        
        # Start progress bar
        self.progress.config(mode="indeterminate")
        self.progress.start(15)

        # Run in background thread
        thread = threading.Thread(
            target=self._do_receive,
            daemon=True
        )
        thread.start()

    def _do_receive(self):
        """Runs the actual receive in a thread. Reports back via callback."""
        def status_cb(msg):
            self.root.after(0, lambda m=msg: self._log(m))
            if "[INFO] Receiving encrypted file data" in msg:
                self.root.after(0, lambda: self.progress.stop())
                self.root.after(0, lambda: self.progress.config(mode="determinate", value=0, maximum=100))
                
        def progress_cb(current, total):
            if total > 0:
                percent = (current / total) * 100
                self.root.after(0, lambda p=percent: self.progress.config(value=p))
                
        try:
            success, save_path, hash_or_error = receive_file(
                status_callback=status_cb,
                stop_event=self.stop_event,
                progress_callback=progress_cb
            )

            if success:
                self.root.after(0, lambda: self._on_success(save_path, hash_or_error))
            else:
                self.root.after(0, lambda: self._on_failure(hash_or_error))
        except Exception as e:
            self.root.after(0, lambda err=str(e): self._on_failure(err))

    def _on_success(self, save_path, file_hash):
        """Called when a file is successfully received and verified."""
        filename = os.path.basename(save_path)
        self._log(f"✅ SUCCESS! File received and verified.")
        self._log(f"📁 Saved to: {save_path}")
        self._log(f"🔐 SHA-256: {file_hash}")

        self._set_status(f"✅ File received successfully: {filename}")
        
        self.progress.stop()
        self.progress.config(value=100)

        # Show result card with animation effect
        self.result_card.pack(fill="x", pady=(0, 15), before=self.log_frame)
        
        # Update result panel
        file_size = self._human_size(os.path.getsize(save_path))
        self.result_file_label.config(
            text=f"{filename}  ({file_size})"
        )
        self.result_hash_label.config(text=f"SHA-256: {file_hash[:32]}...")
        self.result_status_label.config(text="✅ Integrity verified — file is authentic", fg=self.success_color)

        # Re-enable button for next transfer
        self.listen_btn.config(state="normal", text="🎧  Start Listening", bg=self.primary_color, cursor="hand2")
        self.stop_btn.config(state="disabled")

        messagebox.showinfo(
            "File Received",
            f"✅ File '{filename}' received and verified successfully!\n\n"
            f"📁 Saved to:\n{save_path}\n\n"
            f"🔐 SHA-256:\n{file_hash}"
        )

    def _on_failure(self, error_msg):
        """Called when something goes wrong."""
        self._log(f"❌ ERROR: {error_msg}")
        self._set_status("❌ Transfer failed or stopped. Check log for details")
        
        self.progress.stop()
        self.progress.config(value=0)

        if "Listening stopped" not in error_msg:
            # Show result card with error
            self.result_card.pack(fill="x", pady=(0, 15), before=self.log_frame)
            
            self.result_file_label.config(text="Transfer Failed", fg=self.error_color)
            self.result_hash_label.config(text="SHA-256: —")
            self.result_status_label.config(text=f"❌ {error_msg}", fg=self.error_color)
            messagebox.showerror("Transfer Failed", str(error_msg))

        self.listen_btn.config(state="normal", text="🎧  Start Listening", bg=self.primary_color, cursor="hand2")
        self.stop_btn.config(state="disabled")

    def _human_size(self, num_bytes):
        """Converts bytes to a human-readable string."""
        for unit in ["B", "KB", "MB", "GB"]:
            if num_bytes < 1024:
                return f"{num_bytes:.1f} {unit}"
            num_bytes /= 1024
        return f"{num_bytes:.1f} TB"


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
    
    
    app = ReceiverApp(root)
    root.mainloop()