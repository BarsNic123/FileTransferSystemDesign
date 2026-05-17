# =============================================================
# sender.py
# Run this on PC 1.
# This script:
#   1. Connects to the receiver over TCP
#   2. Does an RSA key exchange
#   3. Hashes, encrypts, and sends the file
# =============================================================

import socket    # Built-in: for network communication
import struct    # Built-in: for packing numbers into bytes
import os

from crypto_utils import (
    compute_sha256,
    aes_encrypt,
    rsa_encrypt_key,
    import_public_key,
    send_with_length,
)

# ---------------------------------------------------------------
# CONFIGURATION — Edit these before running
# ---------------------------------------------------------------
DEFAULT_HOST = "192.168.1.x"   # Default receiver IP
DEFAULT_PORT = 5001             # Default port
BUFFER_SIZE  = 4096             # How many bytes to send at once


# ---------------------------------------------------------------
# VALIDATION HELPERS
# ---------------------------------------------------------------

def validate_host(host):
    """Checks that the host string is not empty and looks like an IP or hostname."""
    if not host or not host.strip():
        raise ValueError("Host address cannot be empty.")
    if host.strip() == "192.168.1.x":
        raise ValueError("Please set RECEIVER_HOST to the actual IP address of the receiver PC.")
    return host.strip()


def validate_port(port):
    """Checks that the port number is in the valid range."""
    if not isinstance(port, int) or not (1 <= port <= 65535):
        raise ValueError(f"Port must be an integer between 1 and 65535. Got: {port}")
    return port


def validate_filepath(filepath):
    """Checks that the file exists and is not empty."""
    if not filepath or not filepath.strip():
        raise ValueError("File path cannot be empty.")

    filepath = filepath.strip()

    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    if os.path.getsize(filepath) == 0:
        raise ValueError(f"File is empty and cannot be transferred: {filepath}")

    return filepath


# ---------------------------------------------------------------
# MAIN SEND FUNCTION
# ---------------------------------------------------------------

def send_file(filepath, host=DEFAULT_HOST, port=DEFAULT_PORT, status_callback=None, progress_callback=None):
    """
    Full pipeline: validate → hash → encrypt → send.

    Steps:
    1. Validate inputs
    2. Connect to the receiver
    3. RSA key exchange (get receiver's public key)
    4. Generate AES key
    5. Hash the file
    6. Encrypt the file
    7. Send: encrypted AES key, IV, hash, filename, ciphertext
    """
    
    def log(msg):
        print(msg)
        if status_callback:
            status_callback(msg)

    # --- STEP 1: Validate inputs ---
    filepath = validate_filepath(filepath)
    host     = validate_host(host)
    port     = validate_port(port)
    filename = os.path.basename(filepath)  # e.g. "report.pdf"

    log(f"[INFO] Preparing to send: {filename}")

    # --- STEP 2: Connect to receiver ---
    log(f"[INFO] Connecting to {host}:{port} ...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)  # 10-second timeout so we don't wait forever
        sock.connect((host, port))
        log("[INFO] Connected.")
    except ConnectionRefusedError:
        raise ConnectionRefusedError(
            f"Could not connect to {host}:{port}. "
            "Make sure receiver.py is running on PC 2 and the firewall allows connections."
        )
    except socket.timeout:
        raise TimeoutError(f"Connection timed out. Check that PC 2 ({host}) is reachable on the network.")

    try:
        # --- STEP 3: RSA Key Exchange ---
        # Receive receiver's public key
        log("[INFO] Receiving receiver's public key...")
        pub_key_len = struct.unpack(">I", sock.recv(4))[0]
        receiver_pub_key_pem = b""
        while len(receiver_pub_key_pem) < pub_key_len:
            chunk = sock.recv(min(BUFFER_SIZE, pub_key_len - len(receiver_pub_key_pem)))
            if not chunk:
                raise ConnectionError("Connection closed while receiving public key.")
            receiver_pub_key_pem += chunk

        receiver_pub_key = import_public_key(receiver_pub_key_pem)
        log("[INFO] Receiver public key received and imported.")

        # --- STEP 4: Generate AES key ---
        aes_key = os.urandom(32)  # Random 32-byte AES-256 key
        encrypted_aes_key = rsa_encrypt_key(aes_key, receiver_pub_key)
        log("[INFO] AES key generated and encrypted with receiver's RSA public key.")

        # --- STEP 5: Hash the file BEFORE encryption ---
        log("[INFO] Computing SHA-256 hash of file...")
        file_hash = compute_sha256(filepath)
        log(f"[INFO] SHA-256: {file_hash}")

        # --- STEP 6: Read and encrypt the file ---
        log("[INFO] Reading and encrypting file...")
        with open(filepath, "rb") as f:
            file_data = f.read()

        iv, ciphertext = aes_encrypt(file_data, aes_key)
        log(f"[INFO] File encrypted. Original size: {len(file_data)} bytes, "
              f"Encrypted size: {len(ciphertext)} bytes.")

        # --- STEP 7: Send everything to receiver ---
        # Order matters! Receiver must read in the same order.

        # Send encrypted AES key
        send_with_length(sock, encrypted_aes_key)
        log("[INFO] Sent: encrypted AES key")

        # Send IV (needed for AES decryption)
        send_with_length(sock, iv)
        log("[INFO] Sent: IV")

        # Send SHA-256 hash as UTF-8 string
        send_with_length(sock, file_hash.encode("utf-8"))
        log("[INFO] Sent: SHA-256 hash")

        # Send original filename so receiver knows what to save it as
        send_with_length(sock, filename.encode("utf-8"))
        log("[INFO] Sent: filename")

        # Send encrypted file data with progress tracking
        log("[INFO] Sending encrypted file data...")
        send_with_length(sock, ciphertext, progress_callback=progress_callback)
        log("[INFO] Sent: encrypted file data")

        log("\n[SUCCESS] File sent successfully!")
        return True, file_hash

    except Exception as e:
        log(f"[ERROR] {e}")
        return False, str(e)

    finally:
        sock.close()
        log("[INFO] Connection closed.")


# ---------------------------------------------------------------
# RUN DIRECTLY (without GUI)
# ---------------------------------------------------------------
if __name__ == "__main__":
    test_path = input("Enter the full path of the file to send: ").strip()
    success, result = send_file(test_path, DEFAULT_HOST, DEFAULT_PORT)
    if success:
        print(f"Transfer complete. Hash was: {result}")
    else:
        print(f"Transfer failed: {result}")