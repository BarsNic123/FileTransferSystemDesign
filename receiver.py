# =============================================================
# receiver.py
# Run this on PC 2.
# This script:
#   1. Listens for an incoming connection
#   2. Does an RSA key exchange
#   3. Receives, decrypts, and verifies the file
# =============================================================

import socket    # Built-in: for network communication
import struct    # Built-in: for unpacking length headers
import os

from crypto_utils import (
    verify_sha256,
    aes_decrypt,
    generate_rsa_keypair,
    rsa_decrypt_key,
    export_public_key,
    send_with_length,
)

# ---------------------------------------------------------------
# CONFIGURATION — Edit if needed
# ---------------------------------------------------------------
LISTEN_HOST  = "0.0.0.0"   # Listen on all network interfaces
LISTEN_PORT  = 5001         # Must match the port in sender.py
SAVE_DIR     = "received_files"  # Folder where received files will be saved
BUFFER_SIZE  = 4096


# ---------------------------------------------------------------
# VALIDATION HELPERS
# ---------------------------------------------------------------

def validate_port(port):
    """Checks that the port is a valid integer in range."""
    if not isinstance(port, int) or not (1 <= port <= 65535):
        raise ValueError(f"Port must be between 1 and 65535. Got: {port}")
    return port


def validate_save_dir(directory):
    """
    Checks that the save directory exists, or creates it.
    Raises an error if it can't be created.
    """
    if not directory or not directory.strip():
        raise ValueError("Save directory cannot be empty.")
    directory = directory.strip()
    try:
        os.makedirs(directory, exist_ok=True)  # Create folder if it doesn't exist
    except OSError as e:
        raise OSError(f"Cannot create save directory '{directory}': {e}")
    return directory


def validate_filename(filename):
    """
    Validates that the filename is safe to use on disk.
    Prevents path traversal attacks (e.g. filenames like ../../etc/passwd).
    """
    if not filename or not filename.strip():
        raise ValueError("Received filename is empty.")

    filename = filename.strip()

    # Prevent path traversal: filename must not contain directory separators
    if os.sep in filename or (os.altsep and os.altsep in filename):
        raise ValueError(f"Unsafe filename received (contains path separator): {filename}")

    # Also block filenames starting with dots (hidden files) or containing ".."
    if filename.startswith(".") or ".." in filename:
        raise ValueError(f"Unsafe filename received: {filename}")

    return filename


# ---------------------------------------------------------------
# RECEIVE HELPERS
# ---------------------------------------------------------------

def recv_exact(sock, num_bytes, progress_callback=None):
    """
    Reads exactly num_bytes from the socket.
    Keeps reading until we have all the data — network packets
    can arrive in pieces, so we can't just call recv() once.
    """
    data = b""
    while len(data) < num_bytes:
        chunk = sock.recv(min(BUFFER_SIZE, num_bytes - len(data)))
        if not chunk:
            raise ConnectionError(
                f"Connection closed before all data was received. "
                f"Expected {num_bytes} bytes, got {len(data)}."
            )
        data += chunk
        if progress_callback:
            progress_callback(len(data), num_bytes)
    return data


def recv_with_length(sock, progress_callback=None):
    """
    Reads a length-prefixed message (matching send_with_length in sender.py).
    First reads 4 bytes for the length, then reads that many bytes of data.
    """
    # Read the 4-byte length header
    length_bytes = recv_exact(sock, 4)
    length = struct.unpack(">I", length_bytes)[0]  # Convert to integer

    # Validation: protect against absurdly large claimed sizes (e.g. corrupted header)
    MAX_ALLOWED = 500 * 1024 * 1024  # 500 MB limit
    if length > MAX_ALLOWED:
        raise ValueError(
            f"Received data length {length} bytes exceeds the 500 MB safety limit. "
            "Possible data corruption or malicious sender."
        )

    # Now read exactly that many bytes
    return recv_exact(sock, length, progress_callback=progress_callback)


# ---------------------------------------------------------------
# MAIN RECEIVE FUNCTION
# ---------------------------------------------------------------

def receive_file(status_callback=None, stop_event=None, progress_callback=None):
    """
    Full pipeline: listen → key exchange → receive → decrypt → verify → save.

    status_callback: an optional function(message) that the GUI can pass in
                     to display progress updates in the UI.
    stop_event: an optional threading.Event to cancel listening.
    progress_callback: an optional function(current, total) for the progress bar.

    Steps:
    1. Validate config and prepare save directory
    2. Wait for sender to connect
    3. Send our RSA public key to sender
    4. Receive encrypted AES key, IV, hash, filename, ciphertext
    5. Decrypt AES key using our RSA private key
    6. Decrypt file using AES
    7. Verify SHA-256 hash
    8. Save file to disk
    """

    def log(msg):
        print(msg)
        if status_callback:
            status_callback(msg)

    # --- STEP 1: Setup ---
    validate_port(LISTEN_PORT)
    save_dir = validate_save_dir(SAVE_DIR)

    # Generate RSA key pair for this session
    private_key, public_key = generate_rsa_keypair()
    log("[INFO] RSA key pair generated.")

    # --- STEP 2: Listen for connection ---
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server_sock.bind((LISTEN_HOST, LISTEN_PORT))
    except OSError as e:
        raise OSError(
            f"Cannot bind to port {LISTEN_PORT}. "
            "The port may already be in use. Try a different port or wait a moment. "
            f"Details: {e}"
        )

    server_sock.listen(1)
    server_sock.settimeout(1.0) # Use a timeout so we can periodically check stop_event
    log(f"[INFO] Waiting for connection on port {LISTEN_PORT}...")

    conn = None
    while True:
        if stop_event and stop_event.is_set():
            server_sock.close()
            log("[INFO] Listening cancelled.")
            return False, None, "Listening stopped by user."
        
        try:
            conn, addr = server_sock.accept()
            break
        except socket.timeout:
            continue

    log(f"[INFO] Connected by {addr[0]}:{addr[1]}")

    try:
        # --- STEP 3: Send our RSA public key ---
        pub_key_pem = export_public_key(public_key)
        send_with_length(conn, pub_key_pem)
        log("[INFO] Sent our RSA public key to sender.")

        # --- STEP 4: Receive all data from sender ---
        log("[INFO] Receiving encrypted AES key...")
        encrypted_aes_key = recv_with_length(conn)

        log("[INFO] Receiving IV...")
        iv = recv_with_length(conn)

        log("[INFO] Receiving SHA-256 hash...")
        received_hash = recv_with_length(conn).decode("utf-8")

        # Validate the hash format we received
        if len(received_hash) != 64 or not all(c in "0123456789abcdef" for c in received_hash):
            raise ValueError(f"Received an invalid SHA-256 hash: '{received_hash}'")

        log("[INFO] Receiving filename...")
        filename_bytes = recv_with_length(conn)
        filename = validate_filename(filename_bytes.decode("utf-8"))

        log(f"[INFO] Receiving encrypted file data (filename: {filename})...")
        ciphertext = recv_with_length(conn, progress_callback=progress_callback)
        log(f"[INFO] Received {len(ciphertext)} bytes of encrypted data.")

        # --- STEP 5: Decrypt AES key ---
        log("[INFO] Decrypting AES key with our RSA private key...")
        aes_key = rsa_decrypt_key(encrypted_aes_key, private_key)

        # Validate the decrypted AES key length
        if len(aes_key) != 32:
            raise ValueError(
                f"Decrypted AES key has unexpected length: {len(aes_key)} bytes. Expected 32."
            )
        log("[INFO] AES key decrypted successfully.")

        # --- STEP 6: Decrypt the file ---
        log("[INFO] Decrypting file data with AES-256...")
        file_data = aes_decrypt(iv, ciphertext, aes_key)
        log(f"[INFO] File decrypted. Size: {len(file_data)} bytes.")

        # --- STEP 7: Verify SHA-256 hash ---
        log("[INFO] Verifying file integrity with SHA-256...")
        is_valid = verify_sha256(file_data, received_hash)

        if not is_valid:
            raise ValueError(
                "INTEGRITY CHECK FAILED! The file's SHA-256 hash does not match. "
                "The file may have been tampered with or corrupted during transfer. "
                "File has NOT been saved."
            )

        log("[INFO] Hash verification PASSED. File is intact.")

        # --- STEP 8: Save file ---
        save_path = os.path.join(save_dir, filename)

        # If a file with the same name already exists, add a number suffix
        if os.path.exists(save_path):
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(save_path):
                save_path = os.path.join(save_dir, f"{base}_{counter}{ext}")
                counter += 1
            log(f"[INFO] File already exists. Saving as: {os.path.basename(save_path)}")

        with open(save_path, "wb") as f:
            f.write(file_data)

        log(f"\n[SUCCESS] File saved to: {save_path}")
        return True, save_path, received_hash

    except Exception as e:
        log(f"[ERROR] {e}")
        return False, None, str(e)

    finally:
        if 'conn' in locals() and conn:
            conn.close()
        server_sock.close()
        log("[INFO] Connection closed.")


# ---------------------------------------------------------------
# RUN DIRECTLY (without GUI)
# ---------------------------------------------------------------
if __name__ == "__main__":
    success, path, hash_or_error = receive_file()
    if success:
        print(f"\nFile saved at: {path}")
        print(f"SHA-256 hash : {hash_or_error}")
    else:
        print(f"\nReceive failed: {hash_or_error}")